"""Session Monitor Agent - Detects face-away, tab visibility events"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import structlog
import json

from app.agents.base import BaseAgent
from app.core.config import settings
from app.core.redis_client import get_redis, EventStreamManager, SessionStateManager

logger = structlog.get_logger()

class SessionMonitorAgent(BaseAgent):
    """Agent that monitors proctoring events and detects violations"""
    
    def __init__(self):
        super().__init__("session_monitor")
        self.face_away_threshold = settings.FACE_AWAY_THRESHOLD_SECONDS
        self.consumer_group = "session_monitor_group"
    
    async def process_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a proctoring event"""
        event_type = event.get("event_type")
        session_id = event.get("session_id")
        duration = float(event.get("duration_seconds", 0))
        
        decision = None
        
        if event_type == "face_away":
            if duration >= self.face_away_threshold:
                decision = {
                    "type": "face_away_detected",
                    "session_id": session_id,
                    "duration": duration,
                    "threshold": self.face_away_threshold,
                    "confidence": min(0.95, 0.5 + (duration / self.face_away_threshold) * 0.45)
                }
                await self.log_decision(
                    decision_type="face_away_detected",
                    session_id=session_id,
                    reason=f"Face away for {duration}s (threshold: {self.face_away_threshold}s)",
                    confidence=decision["confidence"],
                    inputs={"event_type": event_type, "duration": duration}
                )
        
        elif event_type == "tab_hidden":
            decision = {
                "type": "tab_switch_detected",
                "session_id": session_id,
                "confidence": 0.99
            }
            await self.log_decision(
                decision_type="tab_switch_detected",
                session_id=session_id,
                reason="Tab visibility changed to hidden",
                confidence=0.99,
                inputs={"event_type": event_type}
            )
        
        elif event_type == "multiple_faces":
            decision = {
                "type": "multiple_faces_detected",
                "session_id": session_id,
                "confidence": float(event.get("confidence", 0.9))
            }
            await self.log_decision(
                decision_type="multiple_faces_detected",
                session_id=session_id,
                reason="Multiple faces detected in frame",
                confidence=decision["confidence"],
                inputs={"event_type": event_type}
            )
        
        if decision:
            redis = await get_redis()
            event_manager = EventStreamManager(redis)
            await event_manager.publish_event("agent:integrity_decision", decision)
        
        return decision
    
    async def run(self):
        """Main monitoring loop"""
        redis = await get_redis()
        event_manager = EventStreamManager(redis)
        
        await event_manager.create_consumer_group("session:*", self.consumer_group)
        
        while self.running:
            try:
                events = await event_manager.read_events_blocking("session:*", block=5000, count=10)
                
                for stream_name, stream_events in events or []:
                    for event_id, event_data in stream_events:
                        parsed_event = {}
                        for k, v in event_data.items():
                            try:
                                parsed_event[k] = json.loads(v) if v.startswith('{') or v.startswith('[') else v
                            except:
                                parsed_event[k] = v
                        
                        session_id = stream_name.split(":")[-1] if ":" in stream_name else None
                        parsed_event["session_id"] = session_id
                        
                        await self.process_event(parsed_event)
                
            except Exception as e:
                logger.error("Session monitor error", error=str(e))
                await asyncio.sleep(1)
