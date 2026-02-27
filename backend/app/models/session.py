"""
Exam session model for tracking candidate exam sessions
"""
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum, Integer, Float, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class SessionStatus(str, enum.Enum):
    PENDING = "pending"           # Session created, not started
    CONSENT_REQUIRED = "consent_required"  # Waiting for proctoring consent
    IN_PROGRESS = "in_progress"   # Exam in progress
    PAUSED = "paused"             # Temporarily paused
    SUBMITTED = "submitted"       # Candidate submitted
    UNDER_REVIEW = "under_review" # Flagged for review
    COMPLETED = "completed"       # Review complete
    CANCELLED = "cancelled"       # Session cancelled


class SessionSeverity(str, enum.Enum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ExamSession(Base):
    """Exam session tracking"""
    __tablename__ = "exam_sessions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    exam_id = Column(String(36), ForeignKey("exams.id"), nullable=False)
    
    # Session status
    status = Column(Enum(SessionStatus), default=SessionStatus.PENDING)
    severity = Column(Enum(SessionSeverity), default=SessionSeverity.NONE)
    
    # Timing
    started_at = Column(DateTime, nullable=True)
    submitted_at = Column(DateTime, nullable=True)
    time_limit_minutes = Column(Integer, default=60)
    
    # Proctoring consent
    consent_given = Column(Boolean, default=False)
    consent_timestamp = Column(DateTime, nullable=True)
    
    # Proctoring data locations
    video_storage_path = Column(String(512), nullable=True)
    
    # Results
    mcq_score = Column(Float, nullable=True)
    coding_score = Column(Float, nullable=True)
    total_score = Column(Float, nullable=True)
    
    # Review
    reviewer_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    review_decision = Column(String(50), nullable=True)  # approve, reject, manual_interview
    review_notes = Column(String(2000), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    
    # Metadata
    metadata = Column(JSON, default=dict)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="sessions", foreign_keys=[user_id])
    exam = relationship("Exam", back_populates="sessions")
    answers = relationship("ExamAnswer", back_populates="session")
    proctoring_events = relationship("ProctoringEvent", back_populates="session")
    
    def __repr__(self):
        return f"<ExamSession {self.id} - {self.status}>"


class ExamAnswer(Base):
    """Individual answer within an exam session"""
    __tablename__ = "exam_answers"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey("exam_sessions.id"), nullable=False)
    question_id = Column(String(36), ForeignKey("exam_questions.id"), nullable=False)
    
    # Answer content (for MCQ: option index, for coding: code string)
    answer_type = Column(String(20), nullable=False)  # "mcq" or "coding"
    answer_content = Column(String(10000), nullable=True)
    
    # For coding tasks
    code_submission = Column(String(50000), nullable=True)
    execution_result = Column(JSON, nullable=True)
    test_results = Column(JSON, nullable=True)
    code_metrics = Column(JSON, nullable=True)  # cyclomatic complexity, line count, etc.
    
    # Scoring
    is_correct = Column(Boolean, nullable=True)
    score = Column(Float, nullable=True)
    max_score = Column(Float, default=1.0)
    
    # Attempt tracking
    attempt_number = Column(Integer, default=1)
    
    # Timestamps
    submitted_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    session = relationship("ExamSession", back_populates="answers")
    question = relationship("ExamQuestion", back_populates="answers")
    
    def __repr__(self):
        return f"<ExamAnswer {self.id} - Q{self.question_id}>"
