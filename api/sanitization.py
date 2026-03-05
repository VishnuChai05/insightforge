"""
Project Prism — Input Sanitization Layer

Provides input validation, sanitization, and security middleware
to protect against injection attacks, XSS, and malicious input.
"""

import re
import html
from typing import Any, Dict, List, Optional, Union
from functools import wraps

from pydantic import BaseModel, validator, field_validator
from fastapi import HTTPException, Request


# ══════════════════════════════════════════════════════════════════════════════
# CONSTANTS & PATTERNS
# ══════════════════════════════════════════════════════════════════════════════

# Maximum lengths for different field types
MAX_LENGTHS = {
    "category": 50,
    "job_id": 64,
    "alert_id": 64,
    "brand": 100,
    "keyword": 100,
    "text_field": 500,
    "long_text": 2000,
}

# Dangerous patterns to block
DANGEROUS_PATTERNS = [
    r"<script[\s\S]*?>[\s\S]*?</script>",  # Script tags
    r"javascript:",  # JavaScript protocol
    r"on\w+\s*=",  # Event handlers (onclick, onerror, etc.)
    r"data:\s*text/html",  # Data URLs with HTML
    r"\{\{.*\}\}",  # Template injection
    r"\$\{.*\}",  # Template literals
    r"<!--[\s\S]*?-->",  # HTML comments (can hide attacks)
    r"<iframe[\s\S]*?>",  # iframes
    r"<object[\s\S]*?>",  # object tags
    r"<embed[\s\S]*?>",  # embed tags
]

# SQL injection patterns
SQL_INJECTION_PATTERNS = [
    r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER|CREATE|TRUNCATE)\b)",
    r"(--)|(;)",  # SQL comments and statement terminators
    r"(\bOR\b\s+\d+\s*=\s*\d+)",  # OR 1=1 style attacks
    r"(\bAND\b\s+\d+\s*=\s*\d+)",  # AND 1=1 style attacks
]

# NoSQL injection patterns
NOSQL_INJECTION_PATTERNS = [
    r"\$where",
    r"\$gt|\$lt|\$ne|\$eq",
    r"\$regex",
    r"\$or|\$and|\$not",
]

# Valid characters for different contexts
VALID_PATTERNS = {
    "alphanumeric": r"^[a-zA-Z0-9]+$",
    "alphanumeric_underscore": r"^[a-zA-Z0-9_]+$",
    "category_id": r"^[a-z]{2}_[a-z]+$",  # e.g., mm_hair, bw_face
    "job_id": r"^[a-zA-Z0-9_-]+$",
    "alert_id": r"^[a-zA-Z0-9_-]+$",
    "safe_text": r"^[a-zA-Z0-9\s\.,!?'\"-]+$",
}


# ══════════════════════════════════════════════════════════════════════════════
# SANITIZATION FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def sanitize_string(
    value: str,
    max_length: int = 500,
    allow_html: bool = False,
    strip_dangerous: bool = True,
) -> str:
    """
    Sanitize a string input.
    
    Args:
        value: Input string to sanitize
        max_length: Maximum allowed length
        allow_html: Whether to allow HTML (default False)
        strip_dangerous: Whether to remove dangerous patterns
        
    Returns:
        Sanitized string
    """
    if not isinstance(value, str):
        value = str(value)
    
    # Trim whitespace
    value = value.strip()
    
    # Enforce length limit
    if len(value) > max_length:
        value = value[:max_length]
    
    # HTML escape if not allowing HTML
    if not allow_html:
        value = html.escape(value)
    
    # Remove dangerous patterns
    if strip_dangerous:
        for pattern in DANGEROUS_PATTERNS:
            value = re.sub(pattern, "", value, flags=re.IGNORECASE)
    
    # Remove null bytes
    value = value.replace("\x00", "")
    
    # Normalize whitespace
    value = " ".join(value.split())
    
    return value


def sanitize_category(category: str) -> str:
    """Validate and sanitize a category ID."""
    category = sanitize_string(category, max_length=MAX_LENGTHS["category"])
    
    if not re.match(VALID_PATTERNS["category_id"], category):
        raise ValueError(f"Invalid category format: {category}")
    
    return category


def sanitize_id(value: str, field_name: str = "id") -> str:
    """Validate and sanitize an ID field (job_id, alert_id, etc.)."""
    value = sanitize_string(value, max_length=MAX_LENGTHS["job_id"])
    
    if not re.match(VALID_PATTERNS["job_id"], value):
        raise ValueError(f"Invalid {field_name} format")
    
    return value


def sanitize_list(
    values: List[str],
    max_items: int = 50,
    max_item_length: int = 100,
) -> List[str]:
    """Sanitize a list of strings."""
    if not isinstance(values, list):
        raise ValueError("Expected a list")
    
    if len(values) > max_items:
        values = values[:max_items]
    
    return [sanitize_string(v, max_length=max_item_length) for v in values]


def sanitize_integer(
    value: Any,
    min_val: int = 0,
    max_val: int = 1000,
    default: int = 0,
) -> int:
    """Validate and constrain an integer value."""
    try:
        value = int(value)
    except (ValueError, TypeError):
        return default
    
    return max(min_val, min(max_val, value))


def check_injection_attacks(value: str) -> bool:
    """
    Check for potential injection attacks.
    
    Returns True if suspicious patterns are detected.
    """
    # Check SQL injection
    for pattern in SQL_INJECTION_PATTERNS:
        if re.search(pattern, value, re.IGNORECASE):
            return True
    
    # Check NoSQL injection
    for pattern in NOSQL_INJECTION_PATTERNS:
        if re.search(pattern, value, re.IGNORECASE):
            return True
    
    return False


def sanitize_request_body(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively sanitize a request body dictionary.
    """
    sanitized = {}
    
    for key, value in data.items():
        # Sanitize the key
        clean_key = sanitize_string(key, max_length=100)
        
        if isinstance(value, str):
            sanitized[clean_key] = sanitize_string(value)
        elif isinstance(value, list):
            sanitized[clean_key] = [
                sanitize_string(v) if isinstance(v, str) else v
                for v in value
            ]
        elif isinstance(value, dict):
            sanitized[clean_key] = sanitize_request_body(value)
        else:
            sanitized[clean_key] = value
    
    return sanitized


# ══════════════════════════════════════════════════════════════════════════════
# PYDANTIC VALIDATORS
# ══════════════════════════════════════════════════════════════════════════════

class SanitizedReportRequest(BaseModel):
    """Report request with built-in sanitization."""
    category: str
    max_pages: int = 2
    
    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        return sanitize_category(v)
    
    @field_validator("max_pages")
    @classmethod
    def validate_max_pages(cls, v: int) -> int:
        return sanitize_integer(v, min_val=1, max_val=5, default=2)


class SanitizedRadarScanRequest(BaseModel):
    """Radar scan request with built-in sanitization."""
    categories: List[str] = ["mm_hair", "bw_hair", "lj_kids"]
    max_signals: int = 50
    
    @field_validator("categories")
    @classmethod
    def validate_categories(cls, v: List[str]) -> List[str]:
        return [sanitize_category(c) for c in v[:10]]  # Max 10 categories
    
    @field_validator("max_signals")
    @classmethod
    def validate_max_signals(cls, v: int) -> int:
        return sanitize_integer(v, min_val=10, max_val=200, default=50)


class SanitizedQueryParams(BaseModel):
    """Common query parameters with sanitization."""
    status: Optional[str] = None
    urgency: Optional[str] = None
    category: Optional[str] = None
    brand: Optional[str] = None
    limit: int = 10
    
    @field_validator("status", "urgency", "brand")
    @classmethod
    def validate_string_params(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return sanitize_string(v, max_length=50)
    
    @field_validator("category")
    @classmethod
    def validate_category(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return sanitize_category(v)
    
    @field_validator("limit")
    @classmethod
    def validate_limit(cls, v: int) -> int:
        return sanitize_integer(v, min_val=1, max_val=100, default=10)


# ══════════════════════════════════════════════════════════════════════════════
# MIDDLEWARE
# ══════════════════════════════════════════════════════════════════════════════

async def sanitization_middleware(request: Request, call_next):
    """
    Middleware to sanitize incoming requests.
    """
    # Check for oversized requests (DoS protection)
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > 1_000_000:  # 1MB limit
        raise HTTPException(status_code=413, detail="Request too large")
    
    # Check for suspicious headers
    user_agent = request.headers.get("user-agent", "")
    if check_injection_attacks(user_agent):
        raise HTTPException(status_code=400, detail="Invalid request")
    
    response = await call_next(request)
    return response


# ══════════════════════════════════════════════════════════════════════════════
# DECORATOR FOR ROUTE PROTECTION
# ══════════════════════════════════════════════════════════════════════════════

def sanitize_inputs(func):
    """
    Decorator to automatically sanitize function inputs.
    
    Usage:
        @sanitize_inputs
        async def my_route(category: str, limit: int):
            ...
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        sanitized_kwargs = {}
        
        for key, value in kwargs.items():
            if isinstance(value, str):
                # Check for injection attacks first
                if check_injection_attacks(value):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid input in field: {key}"
                    )
                sanitized_kwargs[key] = sanitize_string(value)
            else:
                sanitized_kwargs[key] = value
        
        return await func(*args, **sanitized_kwargs)
    
    return wrapper


# ══════════════════════════════════════════════════════════════════════════════
# CONTENT SECURITY HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def get_security_headers() -> Dict[str, str]:
    """Get recommended security headers for responses."""
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Content-Security-Policy": (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self' https://api.groq.com https://*.upstash.io"
        ),
    }
