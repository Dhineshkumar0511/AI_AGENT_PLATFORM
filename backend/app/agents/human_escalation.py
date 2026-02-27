"""Human Escalation Agent - Escalates flagged sessions for human review"""
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional
import structlog
import json

from app.agents.base import BaseAgent
from app.core.redis_client import get_redis, EventStreamManager
from app.models.session import SessionStatus, SessionSeverity

logger = structlog.get_logger()

class HumanEscalationAgent(BaseAgent):
    """Agent that handles escalation to human reviewers"""
    
    def __init__(self):
        super().__init__("human_escalation")
        self.consumer_group = "human_escalation_group"
    
    async def process_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process escalation requests"""
        session_id = event.get("session_id")
        severity = event.get("severity", "medium")
        reason = event.get("reason", "Flagged for review")
        
        if not session_id:
            return None
        
        severity_map = {"low": SessionSeverity.LOW, "medium": SessionSeverity.MEDIUM, "high": SessionSeverity.HIGH, "critical": SessionSeverity.CRITICAL}
        session_severity = severity_map.get(severity, SessionSeverity.MEDIUM)
        
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
        from sqlalchemy import select
        from app.models.session import ExamSession
        from app.core.config import settings
        
        DATABASE_URL = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
        engine = create_async_engine(DATABASE_URL)
        async_session = async_sessionmaker(engine, class_=AsyncSession)
        
        async with async_session() as session:
            result = await session.execute(select(ExamSession).where(ExamSession.id == session_id))
            exam_session = result.scalar_one_or_none()
            
            if exam_session:
                exam_session.status = SessionStatus.UNDER_REVIEW
                exam_session.severity = session_severity
                exam_session.metadata = exam_session.metadata or {}
                exam_session.metadata["escalation_reason"] = reason
                exam_session.metadata["escalated_at"] = datetime.utcnow().isoformat()
                await session.commit()
        
        decision = {
            "type": "escalation_created",
            "session_id": session_id,
            "severity": severity,
            "reason": reason,
            "assigned_priority": self._calculate_priority(severity)
        }
        
        await self.log_decision(
            decision_type="escalation_created",
            session_id=session_id,
            reason=f"Session escalated: {reason}",
            confidence=0.99,
            inputs={"trigger": event},
            action=f"priority_{decision['assigned_priority']}"
        )
        
        logger.info("Session escalated", session_id=session_id, severity=severity, priority=decision["assigned_priority"])
        
        return decision
    
    def _calculate_priority(self, severity: str) -> int:
        """Calculate review priority (1=highest)"""
        priorities = {"critical": 1, "high": 2, "medium": 3, "low": 4}
        return priorities.get(severity, 3)
    
    async def run(self):
        """Main escalation loop"""
        redis = await get_redis()
        event_manager = EventStreamManager(redis)
        
        await event_manager.create_consumer_group("agent:human_escalation", self.consumer_group)
        
        while self.running:
            try:
                events = await event_manager.read_events_blocking("agent:human_escalation", block=5000, count=10)
                
                for stream_name, stream_events in events or []:
                    for event_id, event_data in stream_events:
                        parsed_event = {}
                        for k, v in event_data.items():
                            try:
                                parsed_event[k] = json.loads(v) if v.startswith('{') or v.startswith('[') else v
                            except:
                                parsed_event[k] = v
                        
                        await self.process_event(parsed_event)
                
            except Exception as e:
                logger.error("Human escalation error", error=str(e))
                await asyncio.sleep(1)
