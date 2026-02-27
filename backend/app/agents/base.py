"""Base Agent class for all AI agents"""
import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional, Dict, Any
import structlog
import uuid

from app.core.config import settings

logger = structlog.get_logger()

class BaseAgent(ABC):
    """Base class for all AI agents"""
    
    def __init__(self, agent_type: str):
        self.agent_type = agent_type
        self.agent_id = f"{agent_type}_{uuid.uuid4().hex[:8]}"
        self.running = False
        self.decisions_count = 0
        self.last_decision_time: Optional[datetime] = None
        
    @abstractmethod
    async def process_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process an incoming event and return a decision if applicable"""
        pass
    
    @abstractmethod
    async def run(self):
        """Main agent loop"""
        pass
    
    async def log_decision(self, decision_type: str, session_id: str, reason: str, 
                          confidence: float, inputs: Dict, action: Optional[str] = None):
        """Log a decision to the audit log"""
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
        from app.models.audit import AuditLog, AgentType, DecisionType
        from app.core.config import settings
        
        DATABASE_URL = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
        engine = create_async_engine(DATABASE_URL)
        async_session = async_sessionmaker(engine, class_=AsyncSession)
        
        async with async_session() as session:
            audit_log = AuditLog(
                agent_type=AgentType(self.agent_type),
                agent_id=self.agent_id,
                decision_type=DecisionType(decision_type),
                session_id=session_id,
                inputs=inputs,
                reason=reason,
                confidence=confidence,
                action_taken=action
            )
            session.add(audit_log)
            await session.commit()
        
        self.decisions_count += 1
        self.last_decision_time = datetime.utcnow()
        logger.info("Decision logged", agent=self.agent_id, decision=decision_type, session=session_id)
    
    async def start(self):
        """Start the agent"""
        self.running = True
        logger.info("Agent started", agent=self.agent_id)
        await self.run()
    
    async def stop(self):
        """Stop the agent"""
        self.running = False
        logger.info("Agent stopped", agent=self.agent_id)
