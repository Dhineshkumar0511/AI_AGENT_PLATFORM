# Agentic AI Assessment & Proctoring Platform

A production-ready MVP for AI-powered exam assessment with real-time proctoring, intelligent integrity monitoring, and seamless ATS integration.

![Architecture](docs/architecture.png)

## 🌟 Features

### Candidate Experience
- **Exam Interface**: MCQ questions + Monaco-powered code editor
- **Python Code Execution**: Sandboxed execution with test case validation
- **Real-time Feedback**: Instant test results and code metrics
- **Secure Proctoring**: Camera + screen monitoring with consent workflow

### AI-Powered Proctoring
- **Session Monitor Agent**: Detects face-away events, tab switches, multiple faces
- **Integrity Decision Agent**: Issues warnings, analyzes patterns, makes decisions
- **Human Escalation Agent**: Auto-escalates flagged sessions with priority queuing

### Reviewer Dashboard
- **Flagged Sessions Queue**: Priority-sorted review list
- **Event Timeline**: Visual timeline of all proctoring events
- **Code Review**: Syntax-highlighted code submissions
- **Decision Workflow**: Approve, Request Interview, or Reject with notes

### Integration & Reporting
- **JSON Reports**: Comprehensive assessment reports
- **ATS Webhook**: Automatic push to applicant tracking systems
- **Export to S3**: All artifacts stored in MinIO/S3

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (React)                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │    Login    │  │  Exam UI    │  │  Reviewer Dashboard      │  │
│  └──────┬──────┘  └──────┬──────┘  └───────────┬─────────────┘  │
└─────────┼────────────────┼─────────────────────┼────────────────┘
          │                │                     │
          ▼                ▼                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI Backend                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │
│  │   Auth   │  │ Sessions │  │Proctoring│  │    Webhooks      │ │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────────┬─────────┘ │
└───────┼─────────────┼─────────────┼─────────────────┼───────────┘
        │             │             │                 │
        ▼             ▼             ▼                 ▼
┌───────────────┐ ┌────────────┐ ┌─────────────────────────────────┐
│  PostgreSQL   │ │   Redis    │ │           AI Agents             │
│  ┌─────────┐  │ │  Streams   │ │  ┌─────────┐  ┌─────────────┐  │
│  │  Users  │  │ │  ┌─────┐   │ │  │ Session │  │  Integrity  │  │
│  │Sessions │  │ │  │Event│   │ │  │ Monitor │──▶│  Decision  │  │
│  │ Events  │  │ │  │Queue│   │ │  └─────────┘  └──────┬──────┘  │
│  │ Audits  │  │ │  └─────┘   │ │                      ▼         │
│  └─────────┘  │ └────────────┘ │              ┌─────────────┐   │
└───────────────┘                │              │   Human     │   │
                                 │              │ Escalation  │   │
┌───────────────┐ ┌────────────┐ └──────────────┴─────────────┴───┘
│    MinIO      │ │  Sandbox   │
│  ┌─────────┐  │ │ ┌────────┐ │
│  │ Videos  │  │ │ │ Python │ │
│  │  Code   │  │ │ │Executor│ │
│  │ Reports │  │ │ └────────┘ │
│  └─────────┘  │ └────────────┘
└───────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 18+ (for local frontend development)
- Python 3.11+ (for local backend development)

### 1. Clone and Setup

```bash
cd d:\AI_AGENT_PLATFORM

# Copy environment files
copy .env.example .env
copy frontend\.env.example frontend\.env
```

### 2. Start All Services

```bash
docker-compose up -d
```

### 3. Access the Platform

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API Docs | http://localhost:8000/docs |
| MinIO Console | http://localhost:9001 |
| Mock ATS | http://localhost:8002 |

### 4. Default Credentials

- **Admin**: admin@proctor.ai / admin123
- **Reviewer**: reviewer@proctor.ai / admin123

## 📁 Project Structure

```
AI_AGENT_PLATFORM/
├── backend/                 # FastAPI Backend
│   ├── app/
│   │   ├── agents/         # AI Agents
│   │   ├── api/            # REST Endpoints
│   │   ├── core/           # Config, Security, DB
│   │   └── models/         # SQLAlchemy Models
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/               # React Frontend
│   ├── src/
│   │   ├── pages/         # Page Components
│   │   └── stores/        # Zustand Stores
│   └── package.json
├── sandbox/               # Code Execution Service
├── mock_ats/             # ATS Webhook Receiver
├── scripts/              # Utilities
│   ├── generate_test_data.py
│   └── run_simulation.py
├── k8s/                  # Kubernetes Manifests
├── docs/                 # Documentation
│   ├── PLAYBOOK.md      # Operations Guide
│   └── TIMELINE.md      # Development Timeline
├── docker-compose.yml
└── README.md
```

## 🧪 Testing

### Generate Synthetic Data

```bash
python scripts/generate_test_data.py
```

This creates 10 synthetic sessions with:
- 6 honest candidates
- 4 cheating candidates (tab switches, face-away, multiple violations, plagiarism)

### Run Simulation

```bash
python scripts/run_simulation.py
```

Runs 5 concurrent exam sessions with proctoring events.

## 🔧 Configuration

### Agent Thresholds

| Variable | Default | Description |
|----------|---------|-------------|
| `FACE_AWAY_THRESHOLD_SECONDS` | 10 | Face-away detection threshold |
| `FACE_AWAY_WARNING_THRESHOLD_SECONDS` | 20 | Warning trigger threshold |
| `TAB_SWITCH_WARNING_COUNT` | 3 | Tab switches before warning |

### Video Retention

| Variable | Default | Description |
|----------|---------|-------------|
| `VIDEO_RETENTION_DAYS` | 30 | Standard retention period |
| `FLAGGED_SESSION_RETENTION_DAYS` | 90 | Extended retention for flagged |

See [docs/PLAYBOOK.md](docs/PLAYBOOK.md) for detailed tuning guidance.

## ☸️ Kubernetes Deployment

```bash
# Apply all manifests
kubectl apply -f k8s/deployment.yaml

# Check status
kubectl get pods -n proctoring-platform
```

## 📊 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login
- `GET /api/v1/auth/me` - Current user
- `POST /api/v1/auth/consent` - Grant proctoring consent

### Exams
- `GET /api/v1/exams/` - List available exams
- `GET /api/v1/exams/{id}` - Get exam with questions
- `POST /api/v1/exams/{id}/answer` - Submit answer
- `POST /api/v1/exams/{id}/run-code` - Execute code

### Sessions
- `POST /api/v1/sessions/` - Create exam session
- `POST /api/v1/sessions/{id}/start` - Start with consent
- `POST /api/v1/sessions/{id}/submit` - Submit exam

### Proctoring
- `POST /api/v1/proctoring/event` - Submit proctoring event
- `POST /api/v1/proctoring/frame` - Upload video frame
- `WS /api/v1/proctoring/ws/{session_id}` - Real-time events

### Reviewer
- `GET /api/v1/reviewer/flagged` - Get flagged sessions
- `GET /api/v1/reviewer/{id}/detail` - Session details
- `POST /api/v1/reviewer/{id}/review` - Submit review

### Reports
- `GET /api/v1/reports/{session_id}` - Get report
- `POST /api/v1/webhooks/ats/{session_id}` - Send to ATS

## 🔒 Security

- JWT authentication with role-based access
- Proctoring consent tracking
- Sandboxed code execution
- Audit logging for all agent decisions
- CORS configuration

## 📚 Documentation

- [Operations Playbook](docs/PLAYBOOK.md) - Agent tuning, retention policies, review SOP
- [Development Timeline](docs/TIMELINE.md) - 3-week development plan
- API Documentation - Available at `/docs` when running

## 📝 License

MIT License - See LICENSE file for details.

---

Built with ❤️ for secure, fair, and intelligent assessments.
