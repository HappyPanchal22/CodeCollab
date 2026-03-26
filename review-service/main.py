from fastapi import FastAPI, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import pika
import json
import requests

import models
import schemas
from database import engine, get_db

# Create database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="CodeCollab Review Service",
    description="Manage code reviews and comments",
    version="1.0.0"
)

# RabbitMQ connection
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://codecollab:codecollab123@rabbitmq:5672/")
CODE_SERVICE_URL = os.getenv("CODE_SERVICE_URL", "http://code-service:8000")

def publish_to_queue(queue_name: str, message: dict):
    """Publish message to RabbitMQ queue"""
    try:
        connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
        channel = connection.channel()
        channel.queue_declare(queue=queue_name, durable=True)
        channel.basic_publish(
            exchange='',
            routing_key=queue_name,
            body=json.dumps(message),
            properties=pika.BasicProperties(delivery_mode=2)
        )
        connection.close()
        print(f"Published to {queue_name}: {message}")
    except Exception as e:
        print(f"Failed to publish to RabbitMQ: {e}")

# Health check
@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "review-service"}


# ==================== CREATE REVIEW ====================
@app.post("/reviews", response_model=schemas.ReviewResponse, status_code=status.HTTP_201_CREATED)
def create_review(
    review: schemas.ReviewCreate,
    user_id: int = Header(..., alias="X-User-ID"),
    db: Session = Depends(get_db)
):
    """
    Add a review/comment to a submission
    
    - **submission_id**: Which submission to review
    - **comment**: Your review comment
    - **line_number**: Specific line number (optional)
    - **parent_id**: Reply to another comment (optional)
    - **type**: comment/approve/reject
    """
    
    # Create review
    db_review = models.Review(
        submission_id=review.submission_id,
        user_id=user_id,
        comment=review.comment,
        line_number=review.line_number,
        parent_id=review.parent_id,
        type=review.type
    )
    
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    
    # Publish notification
    publish_to_queue("notifications", {
        "type": "review_created",
        "review_id": db_review.id,
        "submission_id": review.submission_id,
        "user_id": user_id,
        "comment": review.comment[:100]  # First 100 chars
    })
    
    return db_review


# ==================== LIST REVIEWS ====================
@app.get("/reviews", response_model=List[schemas.ReviewResponse])
def list_reviews(
    submission_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    List reviews with optional filters
    
    - **submission_id**: Filter by submission
    - **skip**: Pagination offset
    - **limit**: Max reviews to return
    """
    
    query = db.query(models.Review)
    
    if submission_id:
        query = query.filter(models.Review.submission_id == submission_id)
    
    reviews = query.order_by(models.Review.created_at.desc()).offset(skip).limit(limit).all()
    return reviews


# ==================== GET SINGLE REVIEW ====================
@app.get("/reviews/{review_id}", response_model=schemas.ReviewResponse)
def get_review(review_id: int, db: Session = Depends(get_db)):
    """Get a specific review by ID"""
    
    review = db.query(models.Review).filter(models.Review.id == review_id).first()
    
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    return review


# ==================== UPDATE REVIEW ====================
@app.put("/reviews/{review_id}", response_model=schemas.ReviewResponse)
def update_review(
    review_id: int,
    review_update: schemas.ReviewUpdate,
    user_id: int = Header(..., alias="X-User-ID"),
    db: Session = Depends(get_db)
):
    """Update a review (only owner can update)"""
    
    db_review = db.query(models.Review).filter(models.Review.id == review_id).first()
    
    if not db_review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    # Check ownership
    if db_review.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to update this review")
    
    # Update
    if review_update.comment:
        db_review.comment = review_update.comment
    
    db.commit()
    db.refresh(db_review)
    
    return db_review


# ==================== DELETE REVIEW ====================
@app.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    review_id: int,
    user_id: int = Header(..., alias="X-User-ID"),
    db: Session = Depends(get_db)
):
    """Delete a review (only owner can delete)"""
    
    db_review = db.query(models.Review).filter(models.Review.id == review_id).first()
    
    if not db_review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    if db_review.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this review")
    
    db.delete(db_review)
    db.commit()
    
    return None


# ==================== APPROVE SUBMISSION ====================
@app.post("/submissions/{submission_id}/approve", response_model=schemas.ReviewResponse)
def approve_submission(
    submission_id: int,
    approval: schemas.ApprovalRequest,
    user_id: int = Header(..., alias="X-User-ID"),
    db: Session = Depends(get_db)
):
    """
    Approve a submission
    Creates an "approve" type review
    """
    
    # Create approval review
    db_review = models.Review(
        submission_id=submission_id,
        user_id=user_id,
        comment=approval.comment or "Approved!",
        type="approve"
    )
    
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    
    # Update submission status in Code Service
    try:
        response = requests.put(
            f"{CODE_SERVICE_URL}/submissions/{submission_id}",
            json={"status": "approved"},
            headers={"X-User-ID": str(user_id)}
        )
    except Exception as e:
        print(f"Failed to update submission status: {e}")
    
    # Publish notification
    publish_to_queue("notifications", {
        "type": "submission_approved",
        "submission_id": submission_id,
        "user_id": user_id
    })
    
    return db_review


# ==================== REJECT SUBMISSION ====================
@app.post("/submissions/{submission_id}/reject", response_model=schemas.ReviewResponse)
def reject_submission(
    submission_id: int,
    rejection: schemas.ApprovalRequest,
    user_id: int = Header(..., alias="X-User-ID"),
    db: Session = Depends(get_db)
):
    """
    Reject a submission
    Creates a "reject" type review
    """
    
    if not rejection.comment:
        raise HTTPException(status_code=400, detail="Rejection reason required")
    
    # Create rejection review
    db_review = models.Review(
        submission_id=submission_id,
        user_id=user_id,
        comment=rejection.comment,
        type="reject"
    )
    
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    
    # Update submission status in Code Service
    try:
        response = requests.put(
            f"{CODE_SERVICE_URL}/submissions/{submission_id}",
            json={"status": "rejected"},
            headers={"X-User-ID": str(user_id)}
        )
    except Exception as e:
        print(f"Failed to update submission status: {e}")
    
    # Publish notification
    publish_to_queue("notifications", {
        "type": "submission_rejected",
        "submission_id": submission_id,
        "user_id": user_id,
        "reason": rejection.comment
    })
    
    return db_review


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)