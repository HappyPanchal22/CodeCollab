from fastapi import FastAPI, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from typing import List, Optional
import difflib
import os
import pika
import json

import models
import schemas
from database import engine, get_db

# Create database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="CodeCollab Code Service",
    description="Manage code submissions for review",
    version="1.0.0"
)

# RabbitMQ connection (we'll use this later)
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://codecollab:codecollab123@rabbitmq:5672/")

def publish_to_queue(queue_name: str, message: dict):
    """Publish message to RabbitMQ queue"""
    try:
        connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
        channel = connection.channel()
        
        # Declare queue (creates if doesn't exist)
        channel.queue_declare(queue=queue_name, durable=True)
        
        # Publish message
        channel.basic_publish(
            exchange='',
            routing_key=queue_name,
            body=json.dumps(message),
            properties=pika.BasicProperties(delivery_mode=2)  # Persistent
        )
        
        connection.close()
        print(f"Published to {queue_name}: {message}")
    except Exception as e:
        print(f"Failed to publish to RabbitMQ: {e}")

# Health check
@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "code-service"}


# ==================== CREATE SUBMISSION ====================
@app.post("/submissions", response_model=schemas.SubmissionResponse, status_code=status.HTTP_201_CREATED)
def create_submission(
    submission: schemas.SubmissionCreate,
    user_id: int = Header(..., alias="X-User-ID"),  # Get user ID from header
    db: Session = Depends(get_db)
):
    """
    Submit code for review
    
    - **title**: Brief description (e.g., "Fix login bug")
    - **description**: Detailed explanation
    - **original_code**: Code before changes (optional)
    - **modified_code**: Your new code
    - **language**: Programming language (default: python)
    """
    
    # Create submission
    db_submission = models.Submission(
        user_id=user_id,
        title=submission.title,
        description=submission.description,
        original_code=submission.original_code,
        modified_code=submission.modified_code,
        language=submission.language
    )
    
    db.add(db_submission)
    db.commit()
    db.refresh(db_submission)
    
    # Publish to RabbitMQ for notifications
    publish_to_queue("notifications", {
        "type": "submission_created",
        "submission_id": db_submission.id,
        "user_id": user_id,
        "title": submission.title
    })
    
    # Publish to analysis queue
    publish_to_queue("analysis", {
        "submission_id": db_submission.id,
        "code": submission.modified_code,
        "language": submission.language
    })
    
    return db_submission


# ==================== LIST SUBMISSIONS ====================
@app.get("/submissions", response_model=List[schemas.SubmissionResponse])
def list_submissions(
    skip: int = 0,
    limit: int = 10,
    status: Optional[str] = None,
    user_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    List all submissions with optional filters
    
    - **skip**: Number to skip (pagination)
    - **limit**: Max number to return
    - **status**: Filter by status (pending/approved/rejected)
    - **user_id**: Filter by user
    """
    
    query = db.query(models.Submission)
    
    # Apply filters
    if status:
        query = query.filter(models.Submission.status == status)
    if user_id:
        query = query.filter(models.Submission.user_id == user_id)
    
    submissions = query.order_by(models.Submission.created_at.desc()).offset(skip).limit(limit).all()
    return submissions


# ==================== GET SINGLE SUBMISSION ====================
@app.get("/submissions/{submission_id}", response_model=schemas.SubmissionResponse)
def get_submission(submission_id: int, db: Session = Depends(get_db)):
    """Get a specific submission by ID"""
    
    submission = db.query(models.Submission).filter(models.Submission.id == submission_id).first()
    
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    return submission


# ==================== UPDATE SUBMISSION ====================
@app.put("/submissions/{submission_id}", response_model=schemas.SubmissionResponse)
def update_submission(
    submission_id: int,
    submission_update: schemas.SubmissionUpdate,
    user_id: int = Header(..., alias="X-User-ID"),
    db: Session = Depends(get_db)
):
    """Update a submission"""
    
    # Get submission
    db_submission = db.query(models.Submission).filter(models.Submission.id == submission_id).first()
    
    if not db_submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    # Allow status updates from any user (for approvals/rejections)
    # Only check ownership for other fields
    if submission_update.status is None and db_submission.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to update this submission")
    
    # Update fields
    update_data = submission_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_submission, field, value)
    
    db.commit()
    db.refresh(db_submission)
    
    return db_submission
# ==================== DELETE SUBMISSION ====================
@app.delete("/submissions/{submission_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_submission(
    submission_id: int,
    user_id: int = Header(..., alias="X-User-ID"),
    db: Session = Depends(get_db)
):
    """Delete a submission (only owner can delete)"""
    
    db_submission = db.query(models.Submission).filter(models.Submission.id == submission_id).first()
    
    if not db_submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    if db_submission.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this submission")
    
    db.delete(db_submission)
    db.commit()
    
    return None


# ==================== GET CODE DIFF ====================
@app.get("/submissions/{submission_id}/diff", response_model=schemas.DiffResponse)
def get_diff(submission_id: int, db: Session = Depends(get_db)):
    """
    Get code diff (like 'git diff')
    Shows what changed between original and modified code
    """
    
    submission = db.query(models.Submission).filter(models.Submission.id == submission_id).first()
    
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    # If no original code, show entire modified code as additions
    if not submission.original_code:
        lines = submission.modified_code.splitlines()
        diff_text = "\n".join([f"+ {line}" for line in lines])
        return {
            "submission_id": submission_id,
            "diff": diff_text,
            "additions": len(lines),
            "deletions": 0
        }
    
    # Calculate diff using difflib (like git diff)
    original_lines = submission.original_code.splitlines(keepends=True)
    modified_lines = submission.modified_code.splitlines(keepends=True)
    
    diff = difflib.unified_diff(
        original_lines,
        modified_lines,
        fromfile="original",
        tofile="modified",
        lineterm=""
    )
    
    diff_text = "\n".join(diff)
    
    # Count additions/deletions
    additions = diff_text.count("\n+") - 1  # -1 for file header
    deletions = diff_text.count("\n-") - 1
    
    return {
        "submission_id": submission_id,
        "diff": diff_text,
        "additions": max(0, additions),
        "deletions": max(0, deletions)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)