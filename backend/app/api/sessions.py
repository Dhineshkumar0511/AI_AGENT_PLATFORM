"""
Session management API endpoints
"""
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel
import structlog

from app.core.database import get_db
from app.core.security import get_current_user, TokenData
from app.core.redis_client import get_redis, SessionStateManager
from app.models.session import ExamSession, ExamAnswer, SessionStatus, SessionSeverity
from app.models.exam import Exam
from app.models.user import User

router = APIRouter()
logger = structlog.get_logger()


# Schemas
class SessionCreate(BaseModel):
    exam_id: str


class SessionResponse(BaseModel):
    id: str
    exam_id: str
    status: str
    severity: str
    started_at: Optional[datetime]
    time_limit_minutes: int
    consent_given: bool
    mcq_score: Optional[float]
    coding_score: Optional[float]
    total_score: Optional[float]


class SessionStart(BaseModel):
    consent_given: bool


class SessionSubmit(BaseModel):
    pass


@router.post("/", response_model=SessionResponse)
async def create_session(
    session_data: SessionCreate,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new exam session"""
    # Verify exam exists
    result = await db.execute(select(Exam).where(Exam.id == session_data.exam_id))
    exam = result.scalar_one_or_none()
    
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    
    if not exam.is_active:
        raise HTTPException(status_code=400, detail="Exam is not active")
    
    # Check for existing active session
    result = await db.execute(
        select(ExamSession).where(
            and_(
                ExamSession.user_id == current_user.user_id,
                ExamSession.exam_id == session_data.exam_id,
                ExamSession.status.in_([
                    SessionStatus.PENDING,
                    SessionStatus.IN_PROGRESS,
                    SessionStatus.CONSENT_REQUIRED
                ])
            )
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        return SessionResponse(
            id=existing.id,
            exam_id=existing.exam_id,
            status=existing.status.value,
            severity=existing.severity.value,
            started_at=existing.started_at,
            time_limit_minutes=existing.time_limit_minutes,
            consent_given=existing.consent_given,
            mcq_score=existing.mcq_score,
            coding_score=existing.coding_score,
            total_score=existing.total_score
        )
    
    # Create session
    session = ExamSession(
        user_id=current_user.user_id,
        exam_id=session_data.exam_id,
        status=SessionStatus.CONSENT_REQUIRED,
        time_limit_minutes=exam.time_limit_minutes,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    
    # Initialize Redis session state
    redis = await get_redis()
    state_manager = SessionStateManager(redis)
    await state_manager.set_session_state(session.id, {
        "status": "consent_required",
        "user_id": current_user.user_id,
        "exam_id": session_data.exam_id,
        "started_at": None,
        "current_question_index": 0,
        "face_away_total_seconds": 0,
        "tab_hidden_count": 0,
        "warnings_issued": 0,
    })
    
    logger.info("Session created", session_id=session.id, user_id=current_user.user_id)
    
    return SessionResponse(
        id=session.id,
        exam_id=session.exam_id,
        status=session.status.value,
        severity=session.severity.value,
        started_at=session.started_at,
        time_limit_minutes=session.time_limit_minutes,
        consent_given=session.consent_given,
        mcq_score=session.mcq_score,
        coding_score=session.coding_score,
        total_score=session.total_score
    )


@router.post("/{session_id}/start", response_model=SessionResponse)
async def start_session(
    session_id: str,
    start_data: SessionStart,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Start an exam session after consent"""
    result = await db.execute(
        select(ExamSession).where(
            and_(
                ExamSession.id == session_id,
                ExamSession.user_id == current_user.user_id
            )
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status not in [SessionStatus.CONSENT_REQUIRED, SessionStatus.PENDING]:
        raise HTTPException(status_code=400, detail="Session cannot be started")
    
    if not start_data.consent_given:
        raise HTTPException(status_code=400, detail="Proctoring consent required")
    
    # Update session
    session.consent_given = True
    session.consent_timestamp = datetime.utcnow()
    session.started_at = datetime.utcnow()
    session.status = SessionStatus.IN_PROGRESS
    session.video_storage_path = f"sessions/{session.id}"
    await db.commit()
    await db.refresh(session)
    
    # Update Redis state
    redis = await get_redis()
    state_manager = SessionStateManager(redis)
    await state_manager.update_session_state(session.id, {
        "status": "in_progress",
        "started_at": session.started_at.isoformat(),
    })
    
    logger.info("Session started", session_id=session.id)
    
    return SessionResponse(
        id=session.id,
        exam_id=session.exam_id,
        status=session.status.value,
        severity=session.severity.value,
        started_at=session.started_at,
        time_limit_minutes=session.time_limit_minutes,
        consent_given=session.consent_given,
        mcq_score=session.mcq_score,
        coding_score=session.coding_score,
        total_score=session.total_score
    )


@router.post("/{session_id}/submit")
async def submit_session(
    session_id: str,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Submit exam session"""
    result = await db.execute(
        select(ExamSession).where(
            and_(
                ExamSession.id == session_id,
                ExamSession.user_id == current_user.user_id
            )
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != SessionStatus.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="Session is not in progress")
    
    # Calculate scores
    mcq_score = 0.0
    coding_score = 0.0
    
    # Get answers and calculate scores
    answers_result = await db.execute(
        select(ExamAnswer).where(ExamAnswer.session_id == session_id)
    )
    answers = answers_result.scalars().all()
    
    mcq_count = 0
    coding_count = 0
    
    for answer in answers:
        if answer.answer_type == "mcq":
            mcq_count += 1
            if answer.is_correct:
                mcq_score += answer.max_score
        elif answer.answer_type == "coding":
            coding_count += 1
            if answer.score:
                coding_score += answer.score
    
    # Normalize scores to percentage
    if mcq_count > 0:
        mcq_score = (mcq_score / mcq_count) * 100
    if coding_count > 0:
        coding_score = (coding_score / coding_count) * 100
    
    total_score = (mcq_score * 0.4 + coding_score * 0.6)  # 40% MCQ, 60% coding
    
    # Update session
    session.status = SessionStatus.SUBMITTED
    session.submitted_at = datetime.utcnow()
    session.mcq_score = mcq_score
    session.coding_score = coding_score
    session.total_score = total_score
    
    # Check if flagged for review
    redis = await get_redis()
    state_manager = SessionStateManager(redis)
    state = await state_manager.get_session_state(session_id)
    
    if state and state.get("warnings_issued", 0) > 0:
        session.status = SessionStatus.UNDER_REVIEW
        session.severity = SessionSeverity.MEDIUM
    
    await db.commit()
    
    logger.info("Session submitted", 
                session_id=session.id, 
                total_score=total_score,
                status=session.status.value)
    
    return {
        "message": "Exam submitted successfully",
        "session_id": session.id,
        "status": session.status.value,
        "mcq_score": mcq_score,
        "coding_score": coding_score,
        "total_score": total_score
    }


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get session details"""
    result = await db.execute(
        select(ExamSession).where(ExamSession.id == session_id)
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Only allow access to own session or reviewers
    if session.user_id != current_user.user_id and current_user.role not in ["reviewer", "admin"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return SessionResponse(
        id=session.id,
        exam_id=session.exam_id,
        status=session.status.value,
        severity=session.severity.value,
        started_at=session.started_at,
        time_limit_minutes=session.time_limit_minutes,
        consent_given=session.consent_given,
        mcq_score=session.mcq_score,
        coding_score=session.coding_score,
        total_score=session.total_score
    )


@router.get("/")
async def list_sessions(
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List sessions for current user"""
    result = await db.execute(
        select(ExamSession).where(ExamSession.user_id == current_user.user_id)
        .order_by(ExamSession.created_at.desc())
    )
    sessions = result.scalars().all()
    
    return [
        SessionResponse(
            id=s.id,
            exam_id=s.exam_id,
            status=s.status.value,
            severity=s.severity.value,
            started_at=s.started_at,
            time_limit_minutes=s.time_limit_minutes,
            consent_given=s.consent_given,
            mcq_score=s.mcq_score,
            coding_score=s.coding_score,
            total_score=s.total_score
        )
        for s in sessions
    ]
