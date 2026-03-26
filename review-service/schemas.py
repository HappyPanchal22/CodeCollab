from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class ReviewCreate(BaseModel):
    """Data needed to create a review"""
    submission_id: int
    comment: str = Field(..., min_length=1)
    line_number: Optional[int] = None  # For line-specific comments
    parent_id: Optional[int] = None  # For replies
    type: str = Field(default="comment")  # comment/approve/reject

class ReviewUpdate(BaseModel):
    """Data that can be updated"""
    comment: Optional[str] = Field(None, min_length=1)

class ReviewResponse(BaseModel):
    """What we return"""
    id: int
    submission_id: int
    user_id: int
    comment: str
    line_number: Optional[int]
    parent_id: Optional[int]
    type: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class ApprovalRequest(BaseModel):
    """Approve/reject a submission"""
    comment: Optional[str] = None