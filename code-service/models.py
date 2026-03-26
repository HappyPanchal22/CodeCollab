from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from database import Base

class Submission(Base):
    """
    Represents a code submission for review
    Like a GitHub Pull Request
    """
    __tablename__ = "submissions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)  # Who submitted
    title = Column(String(200), nullable=False)  # "Fix login bug"
    description = Column(Text)  # Detailed explanation
    original_code = Column(Text)  # Code before changes (optional)
    modified_code = Column(Text, nullable=False)  # Code after changes
    language = Column(String(20), default="python")  # Programming language
    status = Column(String(20), default="pending")  # pending/approved/rejected
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Submission {self.id}: {self.title}>"