"""Redis client for session state and event streaming"""
from typing import Optional, Dict, Any
import json
import structlog

from app.core.config import settings

logger = structlog.get_logger()

# Redis connection singleton
_redis_client = None


class MockRedis:
    """Mock Redis for local development without Redis"""
    def __init__(self):
        self._data = {}
        self._streams = {}
    
    async def get(self, key: str) -> Optional[str]:
        return self._data.get(key)
    
    async def set(self, key: str, value: str, ex: int = None):
        self._data[key] = value
    
    async def hset(self, name: str, key: str = None, value: str = None, mapping: dict = None):
        if name not in self._data:
            self._data[name] = {}
        if mapping:
            self._data[name].update(mapping)
        elif key:
            self._data[name][key] = value
    
    async def hget(self, name: str, key: str) -> Optional[str]:
        return self._data.get(name, {}).get(key)
    
    async def hgetall(self, name: str) -> dict:
        return self._data.get(name, {})
    
    async def xadd(self, stream: str, fields: dict, id: str = "*"):
        if stream not in self._streams:
            self._streams[stream] = []
        self._streams[stream].append(fields)
        return f"{len(self._streams[stream])}-0"
    
    async def xread(self, streams: dict, count: int = None, block: int = None):
        return []
    
    async def xgroup_create(self, name: str, groupname: str, id: str = "$", mkstream: bool = False):
        pass
    
    async def ping(self):
        return True
    
    async def close(self):
        pass


async def init_redis():
    """Initialize Redis connection or use mock"""
    global _redis_client
    
    if settings.REDIS_URL:
        try:
            import redis.asyncio as redis
            _redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            await _redis_client.ping()
            logger.info("Redis connected successfully")
        except Exception as e:
            logger.warning("Redis connection failed, using mock", error=str(e))
            _redis_client = MockRedis()
    else:
        logger.info("Redis URL not configured, using mock Redis")
        _redis_client = MockRedis()


async def get_redis():
    """Get Redis client"""
    global _redis_client
    if _redis_client is None:
        await init_redis()
    return _redis_client


class SessionStateManager:
    """Manages session state in Redis"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
        self.prefix = "session_state:"
    
    async def get_session_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session state from Redis"""
        data = await self.redis.hgetall(f"{self.prefix}{session_id}")
        if not data:
            return None
        
        # Parse JSON fields
        result = {}
        for k, v in data.items():
            try:
                result[k] = json.loads(v) if v.startswith('{') or v.startswith('[') else v
            except:
                result[k] = v
        
        # Convert numeric strings
        for key in ['face_away_total_seconds', 'tab_hidden_count', 'warnings_issued', 'current_question_index']:
            if key in result and isinstance(result[key], str):
                try:
                    result[key] = int(result[key]) if '.' not in result[key] else float(result[key])
                except:
                    pass
        
        return result
    
    async def set_session_state(self, session_id: str, state: Dict[str, Any]):
        """Set session state in Redis"""
        serialized = {}
        for k, v in state.items():
            if isinstance(v, (dict, list)):
                serialized[k] = json.dumps(v)
            elif v is None:
                serialized[k] = ""
            else:
                serialized[k] = str(v)
        
        await self.redis.hset(f"{self.prefix}{session_id}", mapping=serialized)
    
    async def update_session_state(self, session_id: str, updates: Dict[str, Any]):
        """Update specific fields in session state"""
        for k, v in updates.items():
            value = json.dumps(v) if isinstance(v, (dict, list)) else str(v) if v is not None else ""
            await self.redis.hset(f"{self.prefix}{session_id}", k, value)


class EventStreamManager:
    """Manages event streams in Redis"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
    
    async def publish_event(self, stream_name: str, event: Dict[str, Any]):
        """Publish event to stream"""
        serialized = {}
        for k, v in event.items():
            if isinstance(v, (dict, list)):
                serialized[k] = json.dumps(v)
            else:
                serialized[k] = str(v) if v is not None else ""
        
        return await self.redis.xadd(stream_name, serialized)
    
    async def create_consumer_group(self, stream_name: str, group_name: str):
        """Create consumer group for stream"""
        try:
            await self.redis.xgroup_create(stream_name, group_name, id="$", mkstream=True)
        except Exception:
            pass  # Group may already exist
    
    async def read_events_blocking(self, stream_name: str, block: int = 5000, count: int = 10):
        """Read events from stream (blocking)"""
        try:
            return await self.redis.xread({stream_name: "$"}, count=count, block=block)
        except:
            return []
