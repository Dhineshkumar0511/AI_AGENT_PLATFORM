"""Agent runner - Runs all agents"""
import asyncio
import structlog

from app.agents.session_monitor import SessionMonitorAgent
from app.agents.integrity_decision import IntegrityDecisionAgent
from app.agents.human_escalation import HumanEscalationAgent
from app.core.redis_client import init_redis

logger = structlog.get_logger()

async def main():
    """Main agent runner"""
    logger.info("Starting agent orchestrator")
    
    await init_redis()
    
    session_monitor = SessionMonitorAgent()
    integrity_decision = IntegrityDecisionAgent()
    human_escalation = HumanEscalationAgent()
    
    try:
        await asyncio.gather(
            session_monitor.start(),
            integrity_decision.start(),
            human_escalation.start()
        )
    except KeyboardInterrupt:
        logger.info("Shutting down agents")
        await session_monitor.stop()
        await integrity_decision.stop()
        await human_escalation.stop()

if __name__ == "__main__":
    asyncio.run(main())
