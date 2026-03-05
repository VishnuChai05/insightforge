"""
Project Prism — Error Monitoring & Logging

Provides centralized error handling, Sentry integration,
and structured logging for production monitoring.
"""

import os
import sys
import logging
import traceback
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Callable
from functools import wraps
from contextlib import contextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# Try to import Sentry
try:
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.starlette import StarletteIntegration
    SENTRY_AVAILABLE = True
except ImportError:
    SENTRY_AVAILABLE = False


# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
SENTRY_DSN = os.environ.get("SENTRY_DSN", "")
ENVIRONMENT = os.environ.get("ENVIRONMENT", "development")
VERSION = os.environ.get("APP_VERSION", "1.0.0")


# ══════════════════════════════════════════════════════════════════════════════
# LOGGER SETUP
# ══════════════════════════════════════════════════════════════════════════════

class StructuredFormatter(logging.Formatter):
    """JSON-structured log formatter for production."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": traceback.format_exception(*record.exc_info),
            }
        
        # Add extra fields
        if hasattr(record, "extra_data"):
            log_data["extra"] = record.extra_data
        
        # Simple format for development
        if ENVIRONMENT == "development":
            return f"[{record.levelname}] {record.name}: {record.getMessage()}"
        
        # JSON for production
        import json
        return json.dumps(log_data)


def setup_logging() -> logging.Logger:
    """Configure application logging."""
    logger = logging.getLogger("prism")
    logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(StructuredFormatter())
    logger.addHandler(handler)
    
    return logger


# Global logger
logger = setup_logging()


# ══════════════════════════════════════════════════════════════════════════════
# SENTRY INTEGRATION
# ══════════════════════════════════════════════════════════════════════════════

def init_sentry(app: Optional[FastAPI] = None):
    """
    Initialize Sentry error tracking.
    
    Call this during app startup to enable error monitoring.
    """
    if not SENTRY_AVAILABLE:
        logger.warning("Sentry SDK not installed. Error tracking disabled.")
        return
    
    if not SENTRY_DSN:
        logger.info("SENTRY_DSN not configured. Error tracking disabled.")
        return
    
    try:
        sentry_sdk.init(
            dsn=SENTRY_DSN,
            environment=ENVIRONMENT,
            release=f"prism@{VERSION}",
            traces_sample_rate=0.1,  # 10% of transactions for performance
            profiles_sample_rate=0.1,
            integrations=[
                StarletteIntegration(transaction_style="endpoint"),
                FastApiIntegration(transaction_style="endpoint"),
            ],
            # Don't send PII
            send_default_pii=False,
            # Filter sensitive data
            before_send=_filter_sensitive_data,
        )
        logger.info(f"Sentry initialized for environment: {ENVIRONMENT}")
    except Exception as e:
        logger.error(f"Failed to initialize Sentry: {e}")


def _filter_sensitive_data(event: Dict, hint: Dict) -> Dict:
    """Filter sensitive data before sending to Sentry."""
    # Remove sensitive headers
    if "request" in event:
        headers = event["request"].get("headers", {})
        sensitive_keys = ["authorization", "cookie", "x-api-key"]
        for key in sensitive_keys:
            if key in headers:
                headers[key] = "[FILTERED]"
    
    # Remove sensitive data from breadcrumbs
    if "breadcrumbs" in event:
        for crumb in event["breadcrumbs"].get("values", []):
            if "data" in crumb:
                for key in ["password", "token", "key", "secret"]:
                    if key in str(crumb["data"]).lower():
                        crumb["data"] = "[FILTERED]"
    
    return event


def capture_exception(
    error: Exception,
    context: Optional[Dict[str, Any]] = None,
    user: Optional[Dict[str, Any]] = None,
):
    """
    Capture an exception and send to Sentry.
    
    Args:
        error: The exception to capture
        context: Additional context data
        user: User information (id, email, etc.)
    """
    # Log locally
    logger.error(f"Exception captured: {type(error).__name__}: {error}")
    
    if not SENTRY_AVAILABLE or not SENTRY_DSN:
        return
    
    with sentry_sdk.push_scope() as scope:
        if context:
            for key, value in context.items():
                scope.set_extra(key, value)
        
        if user:
            scope.set_user(user)
        
        sentry_sdk.capture_exception(error)


def capture_message(
    message: str,
    level: str = "info",
    context: Optional[Dict[str, Any]] = None,
):
    """
    Send a message to Sentry.
    
    Args:
        message: Message to send
        level: Log level (debug, info, warning, error, fatal)
        context: Additional context data
    """
    logger.log(getattr(logging, level.upper(), logging.INFO), message)
    
    if not SENTRY_AVAILABLE or not SENTRY_DSN:
        return
    
    with sentry_sdk.push_scope() as scope:
        if context:
            for key, value in context.items():
                scope.set_extra(key, value)
        
        sentry_sdk.capture_message(message, level=level)


# ══════════════════════════════════════════════════════════════════════════════
# ERROR TRACKING DECORATORS
# ══════════════════════════════════════════════════════════════════════════════

def track_errors(func: Callable) -> Callable:
    """
    Decorator to automatically track errors in a function.
    
    Usage:
        @track_errors
        async def my_route():
            ...
    """
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except HTTPException:
            raise  # Let FastAPI handle HTTP exceptions
        except Exception as e:
            capture_exception(e, context={
                "function": func.__name__,
                "args": str(args)[:200],
                "kwargs": {k: str(v)[:100] for k, v in kwargs.items()},
            })
            raise
    
    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except HTTPException:
            raise
        except Exception as e:
            capture_exception(e, context={
                "function": func.__name__,
                "args": str(args)[:200],
                "kwargs": {k: str(v)[:100] for k, v in kwargs.items()},
            })
            raise
    
    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    return sync_wrapper


@contextmanager
def error_context(operation: str, **extra):
    """
    Context manager for tracking errors in a code block.
    
    Usage:
        with error_context("processing_report", report_id="123"):
            # ... code that might fail
    """
    try:
        yield
    except Exception as e:
        capture_exception(e, context={"operation": operation, **extra})
        raise


# ══════════════════════════════════════════════════════════════════════════════
# MIDDLEWARE
# ══════════════════════════════════════════════════════════════════════════════

class ErrorMonitoringMiddleware(BaseHTTPMiddleware):
    """
    Middleware for comprehensive error monitoring and request logging.
    """
    
    async def dispatch(self, request: Request, call_next):
        start_time = datetime.now(timezone.utc)
        
        # Generate request ID
        import uuid
        request_id = str(uuid.uuid4())[:8]
        
        # Log request
        logger.info(
            f"[{request_id}] {request.method} {request.url.path}",
        )
        
        try:
            response = await call_next(request)
            
            # Log response
            duration = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            logger.info(
                f"[{request_id}] Completed {response.status_code} in {duration:.2f}ms"
            )
            
            # Add request ID to response
            response.headers["X-Request-ID"] = request_id
            
            return response
            
        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            # Log error
            logger.error(
                f"[{request_id}] Error after {duration:.2f}ms: {type(e).__name__}: {e}"
            )
            
            # Capture to Sentry
            capture_exception(e, context={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "duration_ms": duration,
            })
            
            raise


# ══════════════════════════════════════════════════════════════════════════════
# EXCEPTION HANDLERS
# ══════════════════════════════════════════════════════════════════════════════

def setup_exception_handlers(app: FastAPI):
    """
    Configure global exception handlers for the FastAPI app.
    """
    
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle HTTP exceptions with consistent format."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": True,
                "status_code": exc.status_code,
                "message": exc.detail,
                "path": str(request.url.path),
            },
            headers=getattr(exc, "headers", None),
        )
    
    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        """Handle validation errors."""
        logger.warning(f"Validation error: {exc}")
        return JSONResponse(
            status_code=400,
            content={
                "error": True,
                "status_code": 400,
                "message": str(exc),
                "type": "validation_error",
            },
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unexpected errors."""
        # Capture to Sentry
        capture_exception(exc, context={
            "path": str(request.url.path),
            "method": request.method,
        })
        
        # Don't expose internal errors in production
        if ENVIRONMENT == "production":
            message = "An unexpected error occurred"
        else:
            message = f"{type(exc).__name__}: {exc}"
        
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "status_code": 500,
                "message": message,
                "type": "internal_error",
            },
        )


# ══════════════════════════════════════════════════════════════════════════════
# HEALTH CHECK HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def check_dependencies() -> Dict[str, Any]:
    """
    Check health of external dependencies.
    Returns status for each dependency.
    """
    status = {
        "redis": "unknown",
        "groq": "unknown",
    }
    
    # Check Redis
    try:
        from api.cache import get_cache
        cache = get_cache()
        cache.set("health_check", "ok")
        status["redis"] = "healthy" if cache.get("health_check") == "ok" else "unhealthy"
    except Exception as e:
        status["redis"] = f"error: {e}"
    
    # Check Groq
    try:
        groq_key = os.environ.get("GROQ_API_KEY", "")
        status["groq"] = "configured" if groq_key else "not_configured"
    except Exception as e:
        status["groq"] = f"error: {e}"
    
    return status
