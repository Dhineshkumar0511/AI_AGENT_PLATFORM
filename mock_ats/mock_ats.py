"""Mock ATS (Applicant Tracking System) Webhook Receiver"""
from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime
from typing import Any
import json
import os

app = FastAPI(title="Mock ATS Service")

# Store received webhooks in memory
received_webhooks = []

class WebhookPayload(BaseModel):
    event_type: str
    timestamp: str
    data: Any

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "mock_ats"}

@app.post("/webhook/assessment")
async def receive_assessment(payload: WebhookPayload):
    """Receive assessment results from proctoring platform"""
    webhook_entry = {
        "received_at": datetime.utcnow().isoformat(),
        "event_type": payload.event_type,
        "timestamp": payload.timestamp,
        "candidate": payload.data.get("candidate", {}),
        "scores": payload.data.get("scores", {}),
        "integrity": payload.data.get("integrity", {}),
        "recommendation": payload.data.get("recommendation", "review")
    }
    
    received_webhooks.append(webhook_entry)
    
    print(f"\n{'='*60}")
    print(f"📨 WEBHOOK RECEIVED: {payload.event_type}")
    print(f"Candidate: {webhook_entry['candidate'].get('name', 'Unknown')}")
    print(f"Email: {webhook_entry['candidate'].get('email', 'Unknown')}")
    print(f"Total Score: {webhook_entry['scores'].get('total_score', 0)}%")
    print(f"Integrity: {webhook_entry['integrity'].get('status', 'unknown')}")
    print(f"Recommendation: {webhook_entry['recommendation']}")
    print(f"{'='*60}\n")
    
    return {
        "status": "received",
        "message": "Assessment data processed successfully",
        "ats_reference_id": f"ATS-{len(received_webhooks):04d}",
        "next_steps": get_next_steps(webhook_entry)
    }

@app.get("/webhooks")
async def list_webhooks():
    """List all received webhooks"""
    return {
        "total": len(received_webhooks),
        "webhooks": received_webhooks
    }

@app.delete("/webhooks")
async def clear_webhooks():
    """Clear all stored webhooks"""
    global received_webhooks
    received_webhooks = []
    return {"message": "All webhooks cleared"}

def get_next_steps(entry: dict) -> list:
    """Determine next steps based on assessment results"""
    recommendation = entry.get("recommendation", "review")
    
    if recommendation == "hire":
        return [
            "Schedule technical interview",
            "Send offer letter preparation",
            "Initiate background check"
        ]
    elif recommendation == "review":
        return [
            "Schedule manual review meeting",
            "Request additional assessment if needed",
            "Contact candidate for clarification"
        ]
    else:
        return [
            "Send rejection notification",
            "Archive candidate profile",
            "Update talent pool status"
        ]

@app.get("/")
async def root():
    return {
        "service": "Mock ATS Webhook Receiver",
        "version": "1.0.0",
        "endpoints": {
            "receive_webhook": "POST /webhook/assessment",
            "list_webhooks": "GET /webhooks",
            "clear_webhooks": "DELETE /webhooks"
        }
    }
