"""
Proctoring event models for tracking behavior
"""
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum, Integer, Float, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class EventType(str, enum.Enum):
    # Face detection events
    FACE_PRESENT = "face_present"
    FACE_AWAY = "face_away"
    MULTIPLE_FACES = "multiple_faces"
    NO_FACE = "no_face"
    
    # Tab/window events
    TAB_VISIBLE = "tab_visible"
    TAB_HIDDEN = "tab_hidden"
    WINDOW_BLUR = "window_blur"
    WINDOW_FOCUS = "window_focus"
    
    # Screen events
    SCREEN_SHARE_START = "screen_share_start"
    SCREEN_SHARE_STOP = "screen_share_stop"
    
    # System events
    SESSION_START = "session_start"
    SESSION_END = "session_end"
    SESSION_PAUSE = "session_pause"
    SESSION_RESUME = "session_resume"
    
    # Agent events
    SOFT_WARNING_ISSUED = "soft_warning_issued"
    ESCALATION_TRIGGERED = "escalation_triggered"
    
    # Submission events
    CODE_SUBMITTED = "code_submitted"
    ANSWER_SUBMITTED = "answer_submitted"


class ProctoringEvent(Base):
    """Individual proctoring events"""
    __tablename__ = "proctoring_events"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey("exam_sessions.id"), nullable=False, index=True)
    
    # Event details
    event_type = Column(Enum(EventType), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Duration tracking (for face_away, tab_hidden, etc.)
    duration_seconds = Column(Float, nullable=True)
    
    # Additional data
    metadata = Column(JSON, default=dict)
    
    # Confidence (for AI-detected events)
    confidence = Column(Float, nullable=True)
    
    # Associated frame/video timestamp
    video_timestamp_ms = Column(Integer, nullable=True)
    frame_path = Column(String(512), nullable=True)
    
    # Processing status
    processed = Column(Boolean, default=False)
    processed_by_agent = Column(String(100), nullable=True)
    
    # Relationships
    session = relationship("ExamSession", back_populates="proctoring_events")
    
    def __repr__(self):
        return f"<ProctoringEvent {self.event_type} at {self.timestamp}>"


class SessionTimeline(Base):
    """Aggregated timeline for session visualization"""
    __tablename__ = "session_timelines"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey("exam_sessions.id"), nullable=False, index=True)
    
    # Time window
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    
    # Aggregated metrics
    face_present_percentage = Column(Float, default=100.0)
    tab_visible_percentage = Column(Float, default=100.0)
    total_face_away_seconds = Column(Float, default=0.0)
    total_tab_hidden_seconds = Column(Float, default=0.0)
    warning_count = Column(Integer, default=0)
    
    # Risk score (0-100)
    risk_score = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<SessionTimeline {self.session_id} - Risk: {self.risk_score}>"
