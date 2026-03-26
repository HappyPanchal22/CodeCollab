from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class SubmissionCreate(BaseModel):
    """Data needed to create a submission"""
    title: str = Field(..., min_length=5, max_length=200)
    description: Optional[str] = None
    original_code: Optional[str] = None
    modified_code: str = Field(..., min_length=1)
    language: str = Field(default="python", max_length=20)

class SubmissionUpdate(BaseModel):
    """Data that can be updated"""
    title: Optional[str] = Field(None, min_length=5, max_length=200)
    description: Optional[str] = None
    original_code: Optional[str] = None
    modified_code: Optional[str] = None
    status: Optional[str] = None  # pending/approved/rejected

class SubmissionResponse(BaseModel):
    """What we return to user"""
    id: int
    user_id: int
    title: str
    description: Optional[str]
    original_code: Optional[str]
    modified_code: str
    language: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class DiffResponse(BaseModel):
    """Code diff like 'git diff'"""
    submission_id: int
    diff: str  # The actual diff text
    additions: int  # Lines added
    deletions: int  # Lines deleted