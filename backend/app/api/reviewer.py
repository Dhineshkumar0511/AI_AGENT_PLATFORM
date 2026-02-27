"""Reviewer Dashboard API"""
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from pydantic import BaseModel
import structlog

from app.core.database import get_db
from app.core.security import get_current_user, require_reviewer, TokenData
from app.core.minio_client import VideoStorageManager
from app.models.session import ExamSession, ExamAnswer, SessionStatus, SessionSeverity
from app.models.proctoring import ProctoringEvent
from app.models.audit import AuditLog
from app.models.user import User

router = APIRouter()
logger = structlog.get_logger()

class ReviewDecision(BaseModel):
    decision: str  # approve, reject, manual_interview
    notes: Optional[str] = None

class FlaggedSessionResponse(BaseModel):
    id: str
    user_name: str
    user_email: str
    exam_title: str
    status: str
    severity: str
    started_at: Optional[datetime]
    submitted_at: Optional[datetime]
    total_score: Optional[float]
    warning_count: int
    face_away_seconds: float
    tab_switches: int

@router.get("/flagged")
async def get_flagged_sessions(
    current_user: TokenData = Depends(require_reviewer),
    db: AsyncSession = Depends(get_db)
):
    """Get flagged sessions for review"""
    result = await db.execute(
        select(ExamSession)
        .where(ExamSession.status == SessionStatus.UNDER_REVIEW)
        .order_by(desc(ExamSession.severity), desc(ExamSession.submitted_at))
    )
    sessions = result.scalars().all()
    
    response = []
    for s in sessions:
        user_result = await db.execute(select(User).where(User.id == s.user_id))
        user = user_result.scalar_one_or_none()
        
        events_result = await db.execute(
            select(ProctoringEvent).where(ProctoringEvent.session_id == s.id)
        )
        events = events_result.scalars().all()
        
        face_away_seconds = sum(e.duration_seconds or 0 for e in events if e.event_type.value == "face_away")
        tab_switches = sum(1 for e in events if e.event_type.value == "tab_hidden")
        warning_count = sum(1 for e in events if e.event_type.value == "soft_warning_issued")
        
        response.append({
            "id": s.id,
            "user_name": user.full_name if user else "Unknown",
            "user_email": user.email if user else "",
            "status": s.status.value,
            "severity": s.severity.value,
            "started_at": s.started_at,
            "submitted_at": s.submitted_at,
            "total_score": s.total_score,
            "warning_count": warning_count,
            "face_away_seconds": face_away_seconds,
            "tab_switches": tab_switches
        })
    
    return response

@router.get("/{session_id}/detail")
async def get_session_detail(
    session_id: str,
    current_user: TokenData = Depends(require_reviewer),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed session info for review"""
    result = await db.execute(select(ExamSession).where(ExamSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    user_result = await db.execute(select(User).where(User.id == session.user_id))
    user = user_result.scalar_one_or_none()
    
    events_result = await db.execute(
        select(ProctoringEvent).where(ProctoringEvent.session_id == session_id).order_by(ProctoringEvent.timestamp)
    )
    events = events_result.scalars().all()
    
    answers_result = await db.execute(
        select(ExamAnswer).where(ExamAnswer.session_id == session_id)
    )
    answers = answers_result.scalars().all()
    
    audit_result = await db.execute(
        select(AuditLog).where(AuditLog.session_id == session_id).order_by(AuditLog.timestamp)
    )
    audit_logs = audit_result.scalars().all()
    
    try:
        storage = VideoStorageManager()
        frames = storage.get_session_frames(session_id)
    except:
        frames = []
    
    return {
        "session": {
            "id": session.id,
            "status": session.status.value,
            "severity": session.severity.value,
            "started_at": session.started_at,
            "submitted_at": session.submitted_at,
            "mcq_score": session.mcq_score,
            "coding_score": session.coding_score,
            "total_score": session.total_score
        },
        "user": {"name": user.full_name, "email": user.email} if user else None,
        "events": [{"id": e.id, "type": e.event_type.value, "timestamp": e.timestamp.isoformat(), "duration": e.duration_seconds} for e in events],
        "answers": [{"question_id": a.question_id, "type": a.answer_type, "code": a.code_submission, "score": a.score, "test_results": a.test_results} for a in answers],
        "audit_logs": [{"agent": a.agent_type.value, "decision": a.decision_type.value, "timestamp": a.timestamp.isoformat(), "reason": a.reason, "confidence": a.confidence} for a in audit_logs],
        "frames": frames[:20]
    }

@router.post("/{session_id}/review")
async def submit_review(
    session_id: str,
    decision: ReviewDecision,
    current_user: TokenData = Depends(require_reviewer),
    db: AsyncSession = Depends(get_db)
):
    """Submit review decision"""
    result = await db.execute(select(ExamSession).where(ExamSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session.review_decision = decision.decision
    session.review_notes = decision.notes
    session.reviewer_id = current_user.user_id
    session.reviewed_at = datetime.utcnow()
    session.status = SessionStatus.COMPLETED
    
    await db.commit()
    logger.info("Review submitted", session_id=session_id, decision=decision.decision)
    
    return {"message": "Review submitted", "decision": decision.decision}
