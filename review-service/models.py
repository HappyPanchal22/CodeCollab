from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from database import Base

class Review(Base):
    """
    Represents a review/comment on a code submission
    Like GitHub PR comments
    """
    __tablename__ = "reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, nullable=False, index=True)  # Which submission
    user_id = Column(Integer, nullable=False, index=True)  # Who wrote the review
    comment = Column(Text, nullable=False)  # The actual comment
    line_number = Column(Integer, nullable=True)  # Specific line (optional)
    parent_id = Column(Integer, ForeignKey("reviews.id"), nullable=True)  # For threaded replies
    type = Column(String(20), default="comment")  # comment/approve/reject
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<Review {self.id} on Submission {self.submission_id}>"