"""
Audit log model for agent decisions and actions
"""
from sqlalchemy import Column, String, DateTime, Enum, Float, JSON, Text
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class AgentType(str, enum.Enum):
    SESSION_MONITOR = "session_monitor"
    INTEGRITY_DECISION = "integrity_decision"
    HUMAN_ESCALATION = "human_escalation"


class DecisionType(str, enum.Enum):
    # Session Monitor decisions
    FACE_AWAY_DETECTED = "face_away_detected"
    TAB_SWITCH_DETECTED = "tab_switch_detected"
    MULTIPLE_FACES_DETECTED = "multiple_faces_detected"
    
    # Integrity Decision Agent decisions
    SOFT_WARNING = "soft_warning"
    HARD_WARNING = "hard_warning"
    SESSION_FLAG = "session_flag"
    SESSION_TERMINATE = "session_terminate"
    
    # Human Escalation Agent decisions
    ESCALATION_CREATED = "escalation_created"
    PRIORITY_ASSIGNED = "priority_assigned"
    REVIEWER_NOTIFIED = "reviewer_notified"


class AuditLog(Base):
    """Audit log for all agent decisions"""
    __tablename__ = "audit_logs"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Agent identification
    agent_type = Column(Enum(AgentType), nullable=False, index=True)
    agent_id = Column(String(100), nullable=False)  # Instance identifier
    
    # Decision details
    decision_type = Column(Enum(DecisionType), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Context
    session_id = Column(String(36), nullable=True, index=True)
    user_id = Column(String(36), nullable=True)
    
    # Decision inputs (what data was used to make the decision)
    inputs = Column(JSON, nullable=False, default=dict)
    
    # Decision reasoning
    reason = Column(Text, nullable=False)
    
    # Confidence score (0.0 - 1.0)
    confidence = Column(Float, nullable=False)
    
    # Action taken
    action_taken = Column(String(500), nullable=True)
    action_result = Column(JSON, nullable=True)
    
    # Metadata
    metadata = Column(JSON, default=dict)
    
    def __repr__(self):
        return f"<AuditLog {self.agent_type}:{self.decision_type} at {self.timestamp}>"


class AgentState(Base):
    """Persistent state for agents"""
    __tablename__ = "agent_states"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_type = Column(Enum(AgentType), nullable=False)
    agent_id = Column(String(100), nullable=False)
    
    # State data
    state = Column(JSON, nullable=False, default=dict)
    
    # Last activity
    last_heartbeat = Column(DateTime, default=datetime.utcnow)
    last_decision = Column(DateTime, nullable=True)
    
    # Statistics
    decisions_count = Column(Float, default=0)
    average_confidence = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<AgentState {self.agent_type}:{self.agent_id}>"
