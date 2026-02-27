"""Integrity Decision Agent - Makes integrity decisions based on event patterns"""
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional
import structlog
import json

from app.agents.base import BaseAgent
from app.core.config import settings
from app.core.redis_client import get_redis, EventStreamManager, SessionStateManager

logger = structlog.get_logger()

class IntegrityDecisionAgent(BaseAgent):
    """Agent that makes integrity decisions based on event patterns"""
    
    def __init__(self):
        super().__init__("integrity_decision")
        self.warning_threshold = settings.FACE_AWAY_WARNING_THRESHOLD_SECONDS
        self.tab_switch_warning_count = settings.TAB_SWITCH_WARNING_COUNT
        self.consumer_group = "integrity_decision_group"
    
    async def process_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process events from session monitor and make integrity decisions"""
        event_type = event.get("type")
        session_id = event.get("session_id")
        
        if not session_id:
            return None
        
        redis = await get_redis()
        state_manager = SessionStateManager(redis)
        state = await state_manager.get_session_state(session_id) or {}
        
        decision = None
        should_warn = False
        should_escalate = False
        
        if event_type == "face_away_detected":
            duration = event.get("duration", 0)
            total_face_away = state.get("face_away_total_seconds", 0)
            
            if duration >= self.warning_threshold:
                warnings_issued = state.get("warnings_issued", 0)
                
                if warnings_issued >= 2:
                    should_escalate = True
                    decision = {
                        "type": "session_flag",
                        "session_id": session_id,
                        "reason": f"Repeated face-away violations ({warnings_issued} warnings)",
                        "severity": "high"
                    }
                else:
                    should_warn = True
                    decision = {
                        "type": "soft_warning",
                        "session_id": session_id,
                        "reason": f"Face away for extended period ({duration}s)",
                        "message": "Please remain visible on camera during the exam."
                    }
                    state["warnings_issued"] = warnings_issued + 1
        
        elif event_type == "tab_switch_detected":
            tab_hidden_count = state.get("tab_hidden_count", 0)
            
            if tab_hidden_count >= self.tab_switch_warning_count:
                warnings_issued = state.get("warnings_issued", 0)
                
                if warnings_issued >= 2:
                    should_escalate = True
                    decision = {
                        "type": "session_flag",
                        "session_id": session_id,
                        "reason": f"Repeated tab switches ({tab_hidden_count} total)",
                        "severity": "high"
                    }
                else:
                    should_warn = True
                    decision = {
                        "type": "soft_warning",
                        "session_id": session_id,
                        "reason": f"Multiple tab switches detected ({tab_hidden_count})",
                        "message": "Please stay on the exam tab. Switching tabs may flag your session."
                    }
                    state["warnings_issued"] = warnings_issued + 1
        
        elif event_type == "multiple_faces_detected":
            should_escalate = True
            decision = {
                "type": "session_flag",
                "session_id": session_id,
                "reason": "Multiple faces detected",
                "severity": "critical"
            }
        
        if decision:
            await state_manager.set_session_state(session_id, state)
            
            confidence = 0.85 if should_warn else 0.95 if should_escalate else 0.7
            
            await self.log_decision(
                decision_type=decision["type"],
                session_id=session_id,
                reason=decision.get("reason", ""),
                confidence=confidence,
                inputs={"trigger_event": event_type, "state": state},
                action="warn" if should_warn else "escalate" if should_escalate else None
            )
            
            if should_warn:
                await self.send_warning(session_id, decision.get("message", ""))
            
            if should_escalate:
                event_manager = EventStreamManager(redis)
                await event_manager.publish_event("agent:human_escalation", decision)
        
        return decision
    
    async def send_warning(self, session_id: str, message: str):
        """Send warning to candidate via WebSocket"""
        from app.api.proctoring import send_warning_to_session
        await send_warning_to_session(session_id, "soft_warning", message)
    
    async def run(self):
        """Main decision loop"""
        redis = await get_redis()
        event_manager = EventStreamManager(redis)
        
        await event_manager.create_consumer_group("agent:integrity_decision", self.consumer_group)
        
        while self.running:
            try:
                events = await event_manager.read_events_blocking("agent:integrity_decision", block=5000, count=10)
                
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
                logger.error("Integrity decision error", error=str(e))
                await asyncio.sleep(1)
