"""
Application configuration settings
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # App
    APP_NAME: str = "Agentic Proctoring Platform"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Database - supports both PostgreSQL and SQLite
    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"
    
    # Redis (optional for local dev)
    REDIS_URL: Optional[str] = None
    
    # MinIO/S3 (optional for local dev)
    MINIO_ENDPOINT: Optional[str] = None
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin123"
    MINIO_BUCKET_VIDEOS: str = "proctoring-videos"
    MINIO_BUCKET_CODE: str = "code-submissions"
    MINIO_BUCKET_REPORTS: str = "reports"
    
    # JWT Auth
    JWT_SECRET: str = "super_secret_jwt_key_change_in_production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60
    
    # Code Sandbox
    SANDBOX_URL: str = "http://localhost:8001"
    SANDBOX_TIMEOUT: int = 10
    SANDBOX_MEMORY_LIMIT: int = 256
    
    # Proctoring thresholds
    FACE_AWAY_THRESHOLD_SECONDS: int = 10
    FACE_AWAY_WARNING_THRESHOLD_SECONDS: int = 20
    TAB_SWITCH_WARNING_COUNT: int = 3
    
    # ATS Integration
    ATS_WEBHOOK_URL: str = "http://localhost:8002/webhook/assessment"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
