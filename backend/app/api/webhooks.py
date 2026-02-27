"""Webhook API for ATS integration"""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import structlog
import httpx

from app.core.database import get_db
from app.core.config import settings
from app.core.security import get_current_user, require_reviewer, TokenData
from app.models.session import ExamSession
from app.models.user import User
from app.api.reports import generate_report

router = APIRouter()
logger = structlog.get_logger()

class WebhookConfig(BaseModel):
    url: str

@router.post("/ats/{session_id}")
async def send_to_ats(
    session_id: str,
    config: WebhookConfig = None,
    current_user: TokenData = Depends(require_reviewer),
    db: AsyncSession = Depends(get_db)
):
    """Send assessment report to ATS webhook"""
    report = await generate_report(session_id, current_user, db)
    
    webhook_url = config.url if config else settings.ATS_WEBHOOK_URL
    
    payload = {
        "event_type": "assessment_completed",
        "timestamp": datetime.utcnow().isoformat(),
        "data": report
    }
    
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(webhook_url, json=payload)
            
            return {
                "message": "Report sent to ATS",
                "status_code": response.status_code,
                "response": response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text
            }
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="ATS webhook timeout")
    except Exception as e:
        logger.error("ATS webhook failed", error=str(e))
        raise HTTPException(status_code=502, detail=f"ATS webhook failed: {str(e)}")

@router.post("/test")
async def test_webhook(payload: dict):
    """Test webhook endpoint"""
    logger.info("Webhook test received", payload=payload)
    return {"status": "received", "timestamp": datetime.utcnow().isoformat(), "payload": payload}
