"""Reports and ATS Webhook API"""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import structlog
import httpx
import json

from app.core.database import get_db
from app.core.config import settings
from app.core.security import get_current_user, TokenData
from app.core.minio_client import BlobStorageManager
from app.models.session import ExamSession, ExamAnswer
from app.models.proctoring import ProctoringEvent
from app.models.user import User

router = APIRouter()
logger = structlog.get_logger()

@router.get("/{session_id}")
async def generate_report(
    session_id: str,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate assessment report JSON"""
    result = await db.execute(select(ExamSession).where(ExamSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.user_id != current_user.user_id and current_user.role not in ["reviewer", "admin"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    user_result = await db.execute(select(User).where(User.id == session.user_id))
    user = user_result.scalar_one_or_none()
    
    answers_result = await db.execute(select(ExamAnswer).where(ExamAnswer.session_id == session_id))
    answers = answers_result.scalars().all()
    
    events_result = await db.execute(select(ProctoringEvent).where(ProctoringEvent.session_id == session_id))
    events = events_result.scalars().all()
    
    report = {
        "report_id": f"RPT-{session_id[:8]}",
        "generated_at": datetime.utcnow().isoformat(),
        "candidate": {
            "id": user.id if user else None,
            "name": user.full_name if user else "Unknown",
            "email": user.email if user else ""
        },
        "session": {
            "id": session.id,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "submitted_at": session.submitted_at.isoformat() if session.submitted_at else None,
            "duration_minutes": (session.submitted_at - session.started_at).total_seconds() / 60 if session.started_at and session.submitted_at else None
        },
        "scores": {
            "mcq_score": session.mcq_score,
            "coding_score": session.coding_score,
            "total_score": session.total_score,
            "passing_threshold": 70
        },
        "integrity": {
            "status": session.severity.value,
            "review_decision": session.review_decision,
            "review_notes": session.review_notes,
            "face_away_incidents": sum(1 for e in events if e.event_type.value == "face_away"),
            "tab_switch_incidents": sum(1 for e in events if e.event_type.value == "tab_hidden"),
            "warnings_issued": sum(1 for e in events if e.event_type.value == "soft_warning_issued")
        },
        "answers": [
            {
                "question_id": a.question_id,
                "type": a.answer_type,
                "is_correct": a.is_correct,
                "score": a.score,
                "max_score": a.max_score,
                "code_metrics": a.code_metrics
            }
            for a in answers
        ],
        "recommendation": "hire" if session.total_score and session.total_score >= 70 and session.severity.value in ["none", "low"] else "review" if session.severity.value in ["medium"] else "reject"
    }
    
    return report

@router.post("/{session_id}/export")
async def export_report(
    session_id: str,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Export and store report"""
    report = await generate_report(session_id, current_user, db)
    
    try:
        storage = BlobStorageManager()
        key = f"reports/{session_id}/report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        storage.upload_file(settings.MINIO_BUCKET_REPORTS, key, json.dumps(report, indent=2).encode(), "application/json")
        
        return {"message": "Report exported", "path": key, "report": report}
    except Exception as e:
        logger.error("Report export failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to export report")
