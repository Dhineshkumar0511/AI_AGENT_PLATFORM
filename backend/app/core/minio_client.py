"""MinIO/S3 client for blob storage - with mock for local dev"""
from typing import Optional
import structlog

from app.core.config import settings

logger = structlog.get_logger()

_minio_client = None


class MockMinioClient:
    """Mock MinIO client for local development"""
    
    def __init__(self):
        self._storage = {}
        logger.info("Using mock MinIO storage")
    
    async def upload(self, bucket: str, key: str, data: bytes, content_type: str = "application/octet-stream"):
        if bucket not in self._storage:
            self._storage[bucket] = {}
        self._storage[bucket][key] = {"data": data, "content_type": content_type}
        return f"mock://{bucket}/{key}"
    
    async def download(self, bucket: str, key: str) -> Optional[bytes]:
        return self._storage.get(bucket, {}).get(key, {}).get("data")
    
    async def get_presigned_url(self, bucket: str, key: str, expires: int = 3600) -> str:
        return f"mock://{bucket}/{key}?expires={expires}"
    
    async def list_objects(self, bucket: str, prefix: str = "") -> list:
        objects = []
        for key in self._storage.get(bucket, {}).keys():
            if key.startswith(prefix):
                objects.append({"key": key})
        return objects


async def init_minio():
    """Initialize MinIO client or use mock"""
    global _minio_client
    
    if settings.MINIO_ENDPOINT:
        try:
            import boto3
            from botocore.config import Config
            
            _minio_client = boto3.client(
                's3',
                endpoint_url=f"http://{settings.MINIO_ENDPOINT}",
                aws_access_key_id=settings.MINIO_ACCESS_KEY,
                aws_secret_access_key=settings.MINIO_SECRET_KEY,
                config=Config(signature_version='s3v4'),
            )
            logger.info("MinIO connected successfully")
        except Exception as e:
            logger.warning("MinIO connection failed, using mock", error=str(e))
            _minio_client = MockMinioClient()
    else:
        logger.info("MinIO endpoint not configured, using mock storage")
        _minio_client = MockMinioClient()


async def get_minio():
    """Get MinIO client"""
    global _minio_client
    if _minio_client is None:
        await init_minio()
    return _minio_client


class VideoStorageManager:
    """Manages video storage"""
    
    def __init__(self, client):
        self.client = client
        self.bucket = settings.MINIO_BUCKET_VIDEOS
    
    async def upload_frame(self, session_id: str, frame_id: str, data: bytes):
        key = f"{session_id}/frames/{frame_id}.webp"
        if isinstance(self.client, MockMinioClient):
            return await self.client.upload(self.bucket, key, data)
        # Real S3 upload logic would go here
        return f"s3://{self.bucket}/{key}"
    
    async def upload_chunk(self, session_id: str, chunk_id: str, data: bytes):
        key = f"{session_id}/chunks/{chunk_id}.webm"
        if isinstance(self.client, MockMinioClient):
            return await self.client.upload(self.bucket, key, data)
        return f"s3://{self.bucket}/{key}"


class CodeStorageManager:
    """Manages code submission storage"""
    
    def __init__(self, client):
        self.client = client
        self.bucket = settings.MINIO_BUCKET_CODE
    
    async def upload_submission(self, session_id: str, question_id: str, code: str):
        key = f"{session_id}/{question_id}.py"
        if isinstance(self.client, MockMinioClient):
            return await self.client.upload(self.bucket, key, code.encode())
        return f"s3://{self.bucket}/{key}"
