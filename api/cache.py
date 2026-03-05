"""
Project Prism — Redis Cache Layer (Upstash)

Persistent cache for Vercel serverless deployment using Upstash Redis.
Falls back to in-memory cache if Redis is not configured.
"""

import json
import os
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger("Project Prism.cache")

# Try to import upstash-redis
try:
    from upstash_redis import Redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("upstash-redis not installed. Using in-memory cache.")


class CacheClient:
    """
    Unified cache client that uses Upstash Redis if available,
    otherwise falls back to in-memory storage.
    """
    
    def __init__(self):
        self._memory_cache: Dict[str, Any] = {}
        self._redis: Optional[Any] = None
        self._initialize_redis()
    
    def _initialize_redis(self):
        """Initialize Redis connection if credentials are available."""
        if not REDIS_AVAILABLE:
            return
        
        redis_url = os.getenv("UPSTASH_REDIS_REST_URL")
        redis_token = os.getenv("UPSTASH_REDIS_REST_TOKEN")
        
        if redis_url and redis_token:
            try:
                self._redis = Redis(url=redis_url, token=redis_token)
                # Test connection
                self._redis.ping()
                logger.info("Connected to Upstash Redis")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                self._redis = None
        else:
            logger.info("Redis credentials not found. Using in-memory cache.")
    
    @property
    def is_persistent(self) -> bool:
        """Check if we're using persistent storage."""
        return self._redis is not None
    
    def _serialize(self, value: Any) -> str:
        """Serialize value for Redis storage."""
        def default_serializer(obj):
            if isinstance(obj, datetime):
                return {"__datetime__": True, "value": obj.isoformat()}
            raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
        
        return json.dumps(value, default=default_serializer)
    
    def _deserialize(self, value: str) -> Any:
        """Deserialize value from Redis storage."""
        def datetime_hook(obj):
            if isinstance(obj, dict) and obj.get("__datetime__"):
                return datetime.fromisoformat(obj["value"])
            return obj
        
        return json.loads(value, object_hook=datetime_hook)
    
    # ══════════════════════════════════════════════════════════════════════════
    # BASIC OPERATIONS
    # ══════════════════════════════════════════════════════════════════════════
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from cache."""
        if self._redis:
            try:
                value = self._redis.get(key)
                if value is None:
                    return default
                return self._deserialize(value)
            except Exception as e:
                logger.error(f"Redis GET error: {e}")
                return self._memory_cache.get(key, default)
        return self._memory_cache.get(key, default)
    
    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> bool:
        """Set a value in cache with optional TTL."""
        if self._redis:
            try:
                serialized = self._serialize(value)
                if ttl_seconds:
                    self._redis.setex(key, ttl_seconds, serialized)
                else:
                    self._redis.set(key, serialized)
                return True
            except Exception as e:
                logger.error(f"Redis SET error: {e}")
        
        # Fallback to memory
        self._memory_cache[key] = value
        return True
    
    def delete(self, key: str) -> bool:
        """Delete a key from cache."""
        if self._redis:
            try:
                self._redis.delete(key)
                return True
            except Exception as e:
                logger.error(f"Redis DELETE error: {e}")
        
        if key in self._memory_cache:
            del self._memory_cache[key]
        return True
    
    def exists(self, key: str) -> bool:
        """Check if key exists."""
        if self._redis:
            try:
                return bool(self._redis.exists(key))
            except Exception as e:
                logger.error(f"Redis EXISTS error: {e}")
        return key in self._memory_cache
    
    # ══════════════════════════════════════════════════════════════════════════
    # LIST OPERATIONS
    # ══════════════════════════════════════════════════════════════════════════
    
    def list_push(self, key: str, value: Any) -> int:
        """Push a value to a list (right side)."""
        if self._redis:
            try:
                serialized = self._serialize(value)
                return self._redis.rpush(key, serialized)
            except Exception as e:
                logger.error(f"Redis RPUSH error: {e}")
        
        # Fallback to memory
        if key not in self._memory_cache:
            self._memory_cache[key] = []
        self._memory_cache[key].append(value)
        return len(self._memory_cache[key])
    
    def list_get_all(self, key: str) -> List[Any]:
        """Get all items from a list."""
        if self._redis:
            try:
                items = self._redis.lrange(key, 0, -1)
                return [self._deserialize(item) for item in items]
            except Exception as e:
                logger.error(f"Redis LRANGE error: {e}")
        
        return self._memory_cache.get(key, [])
    
    def list_set(self, key: str, values: List[Any]) -> bool:
        """Replace entire list with new values."""
        if self._redis:
            try:
                # Delete existing list and push all new values
                self._redis.delete(key)
                if values:
                    serialized = [self._serialize(v) for v in values]
                    self._redis.rpush(key, *serialized)
                return True
            except Exception as e:
                logger.error(f"Redis list_set error: {e}")
        
        self._memory_cache[key] = values
        return True
    
    def list_length(self, key: str) -> int:
        """Get length of a list."""
        if self._redis:
            try:
                return self._redis.llen(key)
            except Exception as e:
                logger.error(f"Redis LLEN error: {e}")
        
        return len(self._memory_cache.get(key, []))
    
    # ══════════════════════════════════════════════════════════════════════════
    # HASH OPERATIONS (for jobs/reports)
    # ══════════════════════════════════════════════════════════════════════════
    
    def hash_set(self, name: str, key: str, value: Any) -> bool:
        """Set a field in a hash."""
        if self._redis:
            try:
                serialized = self._serialize(value)
                self._redis.hset(name, key, serialized)
                return True
            except Exception as e:
                logger.error(f"Redis HSET error: {e}")
        
        # Fallback to memory
        if name not in self._memory_cache:
            self._memory_cache[name] = {}
        self._memory_cache[name][key] = value
        return True
    
    def hash_get(self, name: str, key: str, default: Any = None) -> Any:
        """Get a field from a hash."""
        if self._redis:
            try:
                value = self._redis.hget(name, key)
                if value is None:
                    return default
                return self._deserialize(value)
            except Exception as e:
                logger.error(f"Redis HGET error: {e}")
        
        return self._memory_cache.get(name, {}).get(key, default)
    
    def hash_get_all(self, name: str) -> Dict[str, Any]:
        """Get all fields from a hash."""
        if self._redis:
            try:
                data = self._redis.hgetall(name)
                return {k: self._deserialize(v) for k, v in data.items()}
            except Exception as e:
                logger.error(f"Redis HGETALL error: {e}")
        
        return self._memory_cache.get(name, {})
    
    def hash_delete(self, name: str, key: str) -> bool:
        """Delete a field from a hash."""
        if self._redis:
            try:
                self._redis.hdel(name, key)
                return True
            except Exception as e:
                logger.error(f"Redis HDEL error: {e}")
        
        if name in self._memory_cache and key in self._memory_cache[name]:
            del self._memory_cache[name][key]
        return True


# ══════════════════════════════════════════════════════════════════════════════
# SINGLETON INSTANCE
# ══════════════════════════════════════════════════════════════════════════════

_cache_instance: Optional[CacheClient] = None


def get_cache() -> CacheClient:
    """Get the singleton cache instance."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = CacheClient()
    return _cache_instance


# ══════════════════════════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS FOR API
# ══════════════════════════════════════════════════════════════════════════════

# Cache keys
JOBS_HASH = "prism:jobs"
ALERTS_LIST = "prism:alerts"
SUGGESTIONS_LIST = "prism:suggestions"
LAST_SCAN_KEY = "prism:last_scan"
SCAN_HISTORY_LIST = "prism:scan_history"
MAX_SCAN_HISTORY = 20  # Keep last 20 scans


def get_jobs() -> Dict[str, Any]:
    """Get all jobs."""
    return get_cache().hash_get_all(JOBS_HASH)


def get_job(job_id: str) -> Optional[Any]:
    """Get a specific job."""
    return get_cache().hash_get(JOBS_HASH, job_id)


def save_job(job_id: str, job_data: Any) -> bool:
    """Save a job."""
    return get_cache().hash_set(JOBS_HASH, job_id, job_data)


def get_alerts() -> List[Any]:
    """Get all alerts."""
    return get_cache().list_get_all(ALERTS_LIST)


def set_alerts(alerts: List[Any]) -> bool:
    """Replace all alerts."""
    return get_cache().list_set(ALERTS_LIST, alerts)


def get_suggestions() -> List[Any]:
    """Get all suggestions."""
    return get_cache().list_get_all(SUGGESTIONS_LIST)


def set_suggestions(suggestions: List[Any]) -> bool:
    """Replace all suggestions."""
    return get_cache().list_set(SUGGESTIONS_LIST, suggestions)


def get_last_scan() -> Optional[datetime]:
    """Get last scan timestamp."""
    return get_cache().get(LAST_SCAN_KEY)


def set_last_scan(timestamp: datetime) -> bool:
    """Set last scan timestamp."""
    return get_cache().set(LAST_SCAN_KEY, timestamp, ttl_seconds=3600)  # 1 hour TTL


# ══════════════════════════════════════════════════════════════════════════════
# SCAN HISTORY FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def save_scan_to_history(scan_data: Dict[str, Any]) -> bool:
    """
    Save a scan result to history with timestamp.
    
    Args:
        scan_data: Dict containing:
            - id: Unique scan ID
            - timestamp: When the scan was run
            - categories: List of categories scanned
            - sources: List of sources used
            - alerts_count: Number of alerts generated
            - suggestions_count: Number of suggestions generated
            - alerts: The actual alert data
            - suggestions: The actual suggestion data
    """
    cache = get_cache()
    
    # Get current history
    history = cache.list_get_all(SCAN_HISTORY_LIST)
    
    # Add new scan at the beginning
    history.insert(0, scan_data)
    
    # Keep only last MAX_SCAN_HISTORY scans
    history = history[:MAX_SCAN_HISTORY]
    
    # Save back
    return cache.list_set(SCAN_HISTORY_LIST, history)


def get_scan_history() -> List[Dict[str, Any]]:
    """Get all saved scan history."""
    return get_cache().list_get_all(SCAN_HISTORY_LIST)


def get_scan_by_id(scan_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific scan from history by ID."""
    history = get_scan_history()
    for scan in history:
        if scan.get("id") == scan_id:
            return scan
    return None


def delete_scan_from_history(scan_id: str) -> bool:
    """Delete a specific scan from history."""
    cache = get_cache()
    history = cache.list_get_all(SCAN_HISTORY_LIST)
    
    # Filter out the scan to delete
    new_history = [s for s in history if s.get("id") != scan_id]
    
    if len(new_history) == len(history):
        return False  # Scan not found
    
    return cache.list_set(SCAN_HISTORY_LIST, new_history)


def clear_scan_history() -> bool:
    """Clear all scan history."""
    return get_cache().delete(SCAN_HISTORY_LIST)
