@echo off
echo ==========================================
echo AI PROCTORING PLATFORM - QUICK START
echo ==========================================
echo.

cd /d d:\AI_AGENT_PLATFORM\backend

echo [1/3] Installing Python dependencies...
pip install fastapi uvicorn pydantic pydantic-settings aiosqlite sqlalchemy passlib python-jose httpx structlog python-multipart radon websockets bcrypt --quiet

echo.
echo [2/3] Starting Backend Server...
start "Backend API" cmd /k "cd /d d:\AI_AGENT_PLATFORM\backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

echo.
echo [3/3] Starting Frontend Server...
cd /d d:\AI_AGENT_PLATFORM\frontend
start "Frontend" cmd /k "cd /d d:\AI_AGENT_PLATFORM\frontend && npm install && npm run dev"

echo.
echo ==========================================
echo SERVERS STARTING...
echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:3000
echo API Docs: http://localhost:8000/docs
echo ==========================================
echo.
echo Wait 30 seconds, then open http://localhost:3000
pause
