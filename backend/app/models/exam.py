"""
Exam and question models
"""
from sqlalchemy import Column, String, Boolean, DateTime, Enum, Integer, Float, JSON, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class QuestionType(str, enum.Enum):
    MCQ = "mcq"
    CODING = "coding"


class DifficultyLevel(str, enum.Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Exam(Base):
    """Exam definition"""
    __tablename__ = "exams"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Exam configuration
    time_limit_minutes = Column(Integer, default=60)
    passing_score = Column(Float, default=70.0)
    
    # Question counts
    mcq_count = Column(Integer, default=5)
    coding_count = Column(Integer, default=2)
    
    # Proctoring settings
    proctoring_enabled = Column(Boolean, default=True)
    face_detection_enabled = Column(Boolean, default=True)
    screen_capture_enabled = Column(Boolean, default=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    questions = relationship("ExamQuestion", back_populates="exam")
    sessions = relationship("ExamSession", back_populates="exam")
    
    def __repr__(self):
        return f"<Exam {self.title}>"


class ExamQuestion(Base):
    """Exam question (MCQ or Coding)"""
    __tablename__ = "exam_questions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    exam_id = Column(String(36), nullable=False)
    
    # Question details
    question_type = Column(Enum(QuestionType), nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    difficulty = Column(Enum(DifficultyLevel), default=DifficultyLevel.MEDIUM)
    
    # For MCQ
    options = Column(JSON, nullable=True)  # List of option strings
    correct_option_index = Column(Integer, nullable=True)  # 0-indexed
    
    # For Coding
    starter_code = Column(Text, nullable=True)
    test_cases = Column(JSON, nullable=True)  # List of {input, expected_output}
    hidden_test_cases = Column(JSON, nullable=True)  # Hidden tests for grading
    time_limit_seconds = Column(Integer, default=10)
    memory_limit_mb = Column(Integer, default=256)
    
    # Scoring
    points = Column(Float, default=1.0)
    partial_credit = Column(Boolean, default=False)
    
    # Order
    order_index = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    exam = relationship("Exam", back_populates="questions", foreign_keys=[exam_id])
    answers = relationship("ExamAnswer", back_populates="question")
    
    def __repr__(self):
        return f"<ExamQuestion {self.title} ({self.question_type})>"
