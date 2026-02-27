"""
Proctoring API endpoints for video/event handling
"""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel
import structlog
import base64

from app.core.database import get_db
from app.core.security import get_current_user, TokenData
from app.core.redis_client import get_redis, SessionStateManager, EventStreamManager
from app.core.minio_client import VideoStorageManager
from app.models.session import ExamSession, SessionStatus
from app.models.proctoring import ProctoringEvent, EventType

router = APIRouter()
logger = structlog.get_logger()

# Schemas
class EventSubmit(BaseModel):
    session_id: str
    event_type: str
    timestamp: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    confidence: Optional[float] = None
    metadata: Optional[dict] = None
    video_timestamp_ms: Optional[int] = None

class FrameUpload(BaseModel):
    session_id: str
    timestamp_ms: int
    frame_data: str

# Active WebSocket connections
active_connections: dict = {}

@router.post("/event")
async def submit_event(
    event: EventSubmit,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Submit a proctoring event"""
    result = await db.execute(
        select(ExamSession).where(
            and_(
                ExamSession.id == event.session_id,
                ExamSession.user_id == current_user.user_id,
                ExamSession.status == SessionStatus.IN_PROGRESS
            )
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=403, detail="No active session")
    
    try:
        event_type = EventType(event.event_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid event type")
    
    proctoring_event = ProctoringEvent(
        session_id=event.session_id,
        event_type=event_type,
        timestamp=event.timestamp or datetime.utcnow(),
        duration_seconds=event.duration_seconds,
        confidence=event.confidence,
        metadata=event.metadata or {},
        video_timestamp_ms=event.video_timestamp_ms
    )
    db.add(proctoring_event)
    await db.commit()
    
    redis = await get_redis()
    event_manager = EventStreamManager(redis)
    await event_manager.publish_event(f"session:{event.session_id}", {
        "event_id": proctoring_event.id,
        "event_type": event.event_type,
        "timestamp": proctoring_event.timestamp.isoformat(),
        "duration_seconds": event.duration_seconds or 0,
        "confidence": event.confidence or 1.0
    })
    
    state_manager = SessionStateManager(redis)
    state = await state_manager.get_session_state(event.session_id) or {}
    
    if event_type == EventType.FACE_AWAY:
        state["face_away_total_seconds"] = state.get("face_away_total_seconds", 0) + (event.duration_seconds or 0)
    elif event_type == EventType.TAB_HIDDEN:
        state["tab_hidden_count"] = state.get("tab_hidden_count", 0) + 1
    
    await state_manager.set_session_state(event.session_id, state)
    return {"message": "Event recorded", "event_id": proctoring_event.id}

@router.post("/frame")
async def upload_frame(frame: FrameUpload, current_user: TokenData = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Upload a video frame"""
    result = await db.execute(select(ExamSession).where(and_(ExamSession.id == frame.session_id, ExamSession.user_id == current_user.user_id, ExamSession.status == SessionStatus.IN_PROGRESS)))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="No active session")
    try:
        frame_data = base64.b64decode(frame.frame_data)
        storage = VideoStorageManager()
        path = storage.upload_frame(session_id=frame.session_id, timestamp=frame.timestamp_ms, data=frame_data)
        return {"message": "Frame uploaded", "path": path}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to upload frame")

@router.get("/events/{session_id}")
async def get_session_events(session_id: str, current_user: TokenData = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Get all proctoring events for a session"""
    result = await db.execute(select(ExamSession).where(ExamSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.user_id != current_user.user_id and current_user.role not in ["reviewer", "admin"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    events_result = await db.execute(select(ProctoringEvent).where(ProctoringEvent.session_id == session_id).order_by(ProctoringEvent.timestamp))
    events = events_result.scalars().all()
    return [{"id": e.id, "event_type": e.event_type.value, "timestamp": e.timestamp.isoformat(), "duration_seconds": e.duration_seconds, "confidence": e.confidence, "metadata": e.metadata} for e in events]

@router.websocket("/ws/{session_id}")
async def websocket_proctoring(websocket: WebSocket, session_id: str):
    """WebSocket for real-time proctoring"""
    await websocket.accept()
    active_connections[session_id] = websocket
    try:
        while True:
            data = await websocket.receive_json()
            await websocket.send_json({"status": "ok"})
    except WebSocketDisconnect:
        pass
    finally:
        if session_id in active_connections:
            del active_connections[session_id]

async def send_warning_to_session(session_id: str, warning_type: str, message: str):
    """Send warning to active session"""
    if session_id in active_connections:
        try:
            await active_connections[session_id].send_json({"type": "warning", "warning_type": warning_type, "message": message})
            return True
        except:
            pass
    return False
