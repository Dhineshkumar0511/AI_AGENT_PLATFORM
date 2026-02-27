# 3-Week Development Timeline

## Overview

This document outlines the 3-week development plan for the AI Assessment & Proctoring Platform MVP.

---

## Week 1: Core Infrastructure & Exam Flow

### Days 1-2: Project Setup
- [x] Repository structure
- [x] Docker Compose configuration
- [x] PostgreSQL schema design
- [x] Redis configuration
- [x] MinIO S3 storage setup

### Days 3-4: Authentication & API Gateway
- [x] FastAPI project structure
- [x] JWT authentication
- [x] User registration/login
- [x] Role-based access control
- [x] Proctoring consent workflow

### Days 5-7: Exam Interface
- [x] React + TypeScript frontend setup
- [x] Monaco editor integration
- [x] MCQ question component
- [x] Coding task component
- [x] Exam session management
- [x] Code execution sandbox

### Week 1 Demo
- Show login flow with JWT
- Demonstrate exam with 5 MCQs + 2 coding tasks
- Run code and show test results

---

## Week 2: Proctoring & AI Agents

### Days 8-9: Video Capture
- [x] WebRTC camera capture
- [x] Screen sharing capture
- [x] Video chunk upload to MinIO
- [x] Frame extraction

### Days 10-11: Behavior Detection
- [x] Face detection integration
- [x] Tab visibility event handling
- [x] Event storage in PostgreSQL
- [x] Real-time event streaming via WebSocket

### Days 12-14: AI Agents
- [x] Session Monitor Agent
- [x] Integrity Decision Agent
- [x] Human Escalation Agent
- [x] Redis Streams for agent communication
- [x] Audit logging for all decisions

### Week 2 Demo
- Show proctoring with camera feed
- Simulate face-away events
- Show warning notifications
- Demonstrate session flagging

---

## Week 3: Dashboard, Reports & Deployment

### Days 15-16: Reviewer Dashboard
- [x] Flagged sessions list
- [x] Session detail view
- [x] Event timeline visualization
- [x] Code snapshot display
- [x] Review decision workflow

### Days 17-18: Reporting & Integration
- [x] JSON report generation
- [x] Report export to MinIO
- [x] ATS webhook integration
- [x] Mock ATS receiver

### Days 19-20: Kubernetes & Testing
- [x] Kubernetes manifests
- [x] Synthetic test data generator
- [x] Simulation scripts
- [x] Load testing (5 concurrent sessions)

### Day 21: Documentation & Polish
- [x] API documentation (Swagger)
- [x] Operations playbook
- [x] README with setup instructions
- [x] Timeline document

### Week 3 Demo
- Run 5 parallel simulated exams
- Show session flagging in real-time
- Review flagged session
- Export and send report to mock ATS

---

## Acceptance Criteria Status

| Criterion | Status |
|-----------|--------|
| 5 MCQs + 2 coding tasks | ✅ Complete |
| Camera + screen proctoring | ✅ Complete |
| Face detection (face-away/present) | ✅ Complete |
| Tab visibility events | ✅ Complete |
| Session Monitor Agent | ✅ Complete |
| Integrity Decision Agent | ✅ Complete |
| Human Escalation Agent | ✅ Complete |
| Sandboxed Python execution | ✅ Complete |
| Code metrics (complexity, lines) | ✅ Complete |
| Reviewer dashboard | ✅ Complete |
| Event timeline | ✅ Complete |
| JSON report export | ✅ Complete |
| ATS webhook | ✅ Complete |
| 5 concurrent sessions | ✅ Complete |
| 90% detection rate | ⏳ Pending validation |
| <3s dashboard render | ⏳ Pending validation |
| Kubernetes deployment | ✅ Complete |

---

## Quick Start Commands

```bash
# Start all services
docker-compose up -d

# Generate test data
python scripts/generate_test_data.py

# Run simulation
python scripts/run_simulation.py

# Access the application
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
# MinIO Console: http://localhost:9001
```
