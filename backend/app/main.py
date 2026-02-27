"""
Agentic AI Assessment & Proctoring Platform
Main FastAPI Application
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog

from app.core.config import settings
from app.core.database import init_db
from app.core.redis_client import init_redis
from app.core.minio_client import init_minio
from app.api import auth, sessions, exams, proctoring, reports, webhooks, reviewer

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Agentic Proctoring Platform", environment=settings.ENVIRONMENT)
    
    await init_db()
    await init_redis()
    await init_minio()
    
    logger.info("All services initialized successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Agentic Proctoring Platform")


# Create FastAPI application
app = FastAPI(
    title="Agentic AI Assessment & Proctoring Platform",
    description="""
    A production-ready assessment platform with AI-powered proctoring 
    and agentic real-time integrity decisions.
    
    ## Features
    
    * **Exam Management**: MCQs and coding tasks with Monaco editor
    * **Real-time Proctoring**: Camera and screen capture with face detection
    * **AI Agents**: Session monitoring, integrity decisions, and escalation
    * **Code Execution**: Sandboxed Python execution with automated grading
    * **Reviewer Dashboard**: Flagged sessions with video playback and event timeline
    * **Reporting**: JSON reports and ATS webhook integration
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(sessions.router, prefix="/api/v1/sessions", tags=["Sessions"])
app.include_router(exams.router, prefix="/api/v1/exams", tags=["Exams"])
app.include_router(proctoring.router, prefix="/api/v1/proctoring", tags=["Proctoring"])
app.include_router(reports.router, prefix="/api/v1/reports", tags=["Reports"])
app.include_router(webhooks.router, prefix="/api/v1/webhooks", tags=["Webhooks"])
app.include_router(reviewer.router, prefix="/api/v1/reviewer", tags=["Reviewer Dashboard"])


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Agentic AI Assessment & Proctoring Platform",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error("Unhandled exception", error=str(exc), path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )
