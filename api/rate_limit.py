"""
Project Prism — Rate Limiting Middleware

Implements rate limiting using sliding window algorithm
with Redis (Upstash) as the backend for distributed rate limiting.
"""

import os
import time
import hashlib
from typing import Optional, Tuple
from datetime import datetime

from fastapi import HTTPException, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

try:
    from upstash_redis import Redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

# Rate limit tiers
RATE_LIMITS = {
    "default": {
        "requests": 100,    # requests per window
        "window": 60,       # window in seconds (1 minute)
    },
    "api": {
        "requests": 60,
        "window": 60,
    },
    "scan": {
        "requests": 10,
        "window": 300,      # 10 scans per 5 minutes
    },
    "report": {
        "requests": 20,
        "window": 300,      # 20 reports per 5 minutes
    },
    "demo": {
        "requests": 30,
        "window": 60,
    },
}

# Endpoints and their rate limit tiers
ENDPOINT_TIERS = {
    "/api/radar/scan": "scan",
    "/api/reports": "report",
    "/api/demo/seed": "demo",
}


# ══════════════════════════════════════════════════════════════════════════════
# RATE LIMITER CLASS
# ══════════════════════════════════════════════════════════════════════════════

class RateLimiter:
    """
    Sliding window rate limiter with Redis backend.
    Falls back to in-memory storage if Redis is unavailable.
    """
    
    def __init__(self):
        self._redis: Optional[Redis] = None
        self._memory_store: dict = {}  # Fallback
        self._init_redis()
    
    def _init_redis(self):
        """Initialize Redis connection if available."""
        if not REDIS_AVAILABLE:
            return
        
        url = os.environ.get("UPSTASH_REDIS_REST_URL")
        token = os.environ.get("UPSTASH_REDIS_REST_TOKEN")
        
        if url and token:
            try:
                self._redis = Redis(url=url, token=token)
            except Exception:
                self._redis = None
    
    def _get_client_id(self, request: Request) -> str:
        """Generate a unique client identifier."""
        # Use IP address + User-Agent for identification
        forwarded = request.headers.get("x-forwarded-for", "")
        ip = forwarded.split(",")[0].strip() if forwarded else request.client.host
        user_agent = request.headers.get("user-agent", "")[:100]
        
        # Hash for privacy
        raw = f"{ip}:{user_agent}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]
    
    def _get_tier(self, path: str) -> str:
        """Determine rate limit tier for an endpoint."""
        for endpoint, tier in ENDPOINT_TIERS.items():
            if path.startswith(endpoint):
                return tier
        return "default"
    
    def _get_redis_key(self, client_id: str, tier: str, window_start: int) -> str:
        """Generate Redis key for rate limiting."""
        return f"prism:ratelimit:{client_id}:{tier}:{window_start}"
    
    def check_rate_limit(
        self,
        request: Request,
    ) -> Tuple[bool, int, int, int]:
        """
        Check if request is within rate limits.
        
        Returns:
            Tuple of (allowed, remaining, limit, reset_time)
        """
        client_id = self._get_client_id(request)
        tier = self._get_tier(request.url.path)
        config = RATE_LIMITS.get(tier, RATE_LIMITS["default"])
        
        limit = config["requests"]
        window = config["window"]
        
        current_time = int(time.time())
        window_start = current_time - (current_time % window)
        reset_time = window_start + window
        
        if self._redis:
            return self._check_redis(
                client_id, tier, window_start, limit, reset_time
            )
        else:
            return self._check_memory(
                client_id, tier, window_start, limit, reset_time
            )
    
    def _check_redis(
        self,
        client_id: str,
        tier: str,
        window_start: int,
        limit: int,
        reset_time: int,
    ) -> Tuple[bool, int, int, int]:
        """Check rate limit using Redis."""
        key = self._get_redis_key(client_id, tier, window_start)
        
        try:
            # Increment counter
            current = self._redis.incr(key)
            
            # Set expiry on first request
            if current == 1:
                self._redis.expire(key, RATE_LIMITS[tier]["window"] + 10)
            
            remaining = max(0, limit - current)
            allowed = current <= limit
            
            return (allowed, remaining, limit, reset_time)
            
        except Exception:
            # Fail open on Redis errors
            return (True, limit, limit, reset_time)
    
    def _check_memory(
        self,
        client_id: str,
        tier: str,
        window_start: int,
        limit: int,
        reset_time: int,
    ) -> Tuple[bool, int, int, int]:
        """Check rate limit using in-memory storage."""
        key = f"{client_id}:{tier}:{window_start}"
        
        # Clean old entries
        self._cleanup_memory()
        
        current = self._memory_store.get(key, 0) + 1
        self._memory_store[key] = current
        
        remaining = max(0, limit - current)
        allowed = current <= limit
        
        return (allowed, remaining, limit, reset_time)
    
    def _cleanup_memory(self):
        """Remove expired entries from memory store."""
        current_time = int(time.time())
        max_window = max(c["window"] for c in RATE_LIMITS.values())
        cutoff = current_time - max_window * 2
        
        # Remove old keys
        keys_to_remove = []
        for key in self._memory_store:
            try:
                window_start = int(key.split(":")[-1])
                if window_start < cutoff:
                    keys_to_remove.append(key)
            except (ValueError, IndexError):
                pass
        
        for key in keys_to_remove:
            del self._memory_store[key]


# Global rate limiter instance
_rate_limiter: Optional[RateLimiter] = None


def get_rate_limiter() -> RateLimiter:
    """Get or create rate limiter instance."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter


# ══════════════════════════════════════════════════════════════════════════════
# MIDDLEWARE
# ══════════════════════════════════════════════════════════════════════════════

class RateLimitMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware for rate limiting."""
    
    # Paths to skip rate limiting
    SKIP_PATHS = {"/", "/api", "/api/health", "/api/docs", "/api/openapi.json"}
    
    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip rate limiting for certain paths
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)
        
        # Skip non-API routes
        if not request.url.path.startswith("/api"):
            return await call_next(request)
        
        # Check rate limit
        limiter = get_rate_limiter()
        allowed, remaining, limit, reset_time = limiter.check_rate_limit(request)
        
        # Add rate limit headers
        headers = {
            "X-RateLimit-Limit": str(limit),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str(reset_time),
        }
        
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "Rate limit exceeded",
                    "limit": limit,
                    "reset_at": datetime.fromtimestamp(reset_time).isoformat(),
                    "retry_after": reset_time - int(time.time()),
                },
                headers=headers,
            )
        
        # Process request
        response = await call_next(request)
        
        # Add headers to response
        for key, value in headers.items():
            response.headers[key] = value
        
        return response


# ══════════════════════════════════════════════════════════════════════════════
# DECORATOR FOR CUSTOM LIMITS
# ══════════════════════════════════════════════════════════════════════════════

def rate_limit(requests: int = 60, window: int = 60):
    """
    Decorator for custom rate limits on specific routes.
    
    Usage:
        @app.get("/api/expensive-operation")
        @rate_limit(requests=5, window=300)
        async def expensive_operation():
            ...
    """
    def decorator(func):
        async def wrapper(request: Request, *args, **kwargs):
            limiter = get_rate_limiter()
            
            # Custom check with provided limits
            client_id = limiter._get_client_id(request)
            current_time = int(time.time())
            window_start = current_time - (current_time % window)
            reset_time = window_start + window
            
            key = f"{client_id}:custom:{func.__name__}:{window_start}"
            
            if limiter._redis:
                try:
                    current = limiter._redis.incr(key)
                    if current == 1:
                        limiter._redis.expire(key, window + 10)
                except Exception:
                    current = 0
            else:
                current = limiter._memory_store.get(key, 0) + 1
                limiter._memory_store[key] = current
            
            if current > requests:
                raise HTTPException(
                    status_code=429,
                    detail={
                        "error": "Rate limit exceeded for this endpoint",
                        "limit": requests,
                        "window_seconds": window,
                        "retry_after": reset_time - current_time,
                    }
                )
            
            return await func(request, *args, **kwargs)
        
        wrapper.__name__ = func.__name__
        return wrapper
    
    return decorator
