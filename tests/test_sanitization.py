"""
Project Prism — Sanitization Unit Tests

Tests for the input sanitization layer.
"""

import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from api.sanitization import (
    sanitize_string,
    sanitize_category,
    sanitize_id,
    sanitize_list,
    sanitize_integer,
    check_injection_attacks,
    sanitize_request_body,
    SanitizedReportRequest,
    SanitizedRadarScanRequest,
)


# ══════════════════════════════════════════════════════════════════════════════
# STRING SANITIZATION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestSanitizeString:
    """Tests for sanitize_string function."""
    
    def test_basic_string(self):
        """Test basic string passes through."""
        result = sanitize_string("hello world")
        assert result == "hello world"
    
    def test_trims_whitespace(self):
        """Test whitespace is trimmed."""
        result = sanitize_string("  hello world  ")
        assert result == "hello world"
    
    def test_max_length_enforced(self):
        """Test max length is enforced."""
        long_string = "a" * 1000
        result = sanitize_string(long_string, max_length=100)
        assert len(result) == 100
    
    def test_html_escaped(self):
        """Test HTML is escaped by default."""
        result = sanitize_string("<script>alert('xss')</script>")
        assert "<script>" not in result
        assert "&lt;" in result or "script" not in result.lower()
    
    def test_script_tags_removed(self):
        """Test script tags are removed."""
        result = sanitize_string("<script>alert('xss')</script>", strip_dangerous=True)
        assert "script" not in result.lower() or "&lt;" in result
    
    def test_javascript_protocol_removed(self):
        """Test javascript: protocol is removed."""
        result = sanitize_string("javascript:alert('xss')")
        assert "javascript:" not in result.lower()
    
    def test_event_handlers_removed(self):
        """Test event handlers are removed."""
        result = sanitize_string('onclick="alert(1)"')
        # Should be escaped or stripped
        assert 'onclick=' not in result or "&" in result
    
    def test_null_bytes_removed(self):
        """Test null bytes are removed."""
        result = sanitize_string("hello\x00world")
        assert "\x00" not in result
    
    def test_normalizes_whitespace(self):
        """Test multiple spaces are normalized."""
        result = sanitize_string("hello    world")
        assert result == "hello world"
    
    def test_template_injection_removed(self):
        """Test template injection is removed."""
        result = sanitize_string("{{constructor.constructor('return this')()}}")
        assert "{{" not in result


class TestSanitizeCategory:
    """Tests for sanitize_category function."""
    
    def test_valid_category(self):
        """Test valid category passes."""
        assert sanitize_category("mm_hair") == "mm_hair"
        assert sanitize_category("bw_face") == "bw_face"
        assert sanitize_category("lj_kids") == "lj_kids"
    
    def test_invalid_category_raises(self):
        """Test invalid category raises ValueError."""
        with pytest.raises(ValueError):
            sanitize_category("invalid")
        
        with pytest.raises(ValueError):
            sanitize_category("MM_HAIR")  # Wrong case
        
        with pytest.raises(ValueError):
            sanitize_category("mm-hair")  # Wrong separator


class TestSanitizeId:
    """Tests for sanitize_id function."""
    
    def test_valid_id(self):
        """Test valid IDs pass."""
        assert sanitize_id("job_123") == "job_123"
        assert sanitize_id("alert-456") == "alert-456"
        assert sanitize_id("abc123") == "abc123"
    
    def test_invalid_id_raises(self):
        """Test invalid IDs raise ValueError."""
        with pytest.raises(ValueError):
            sanitize_id("job 123")  # Space
        
        with pytest.raises(ValueError):
            sanitize_id("job<script>")  # Special chars


class TestSanitizeList:
    """Tests for sanitize_list function."""
    
    def test_sanitizes_list_items(self):
        """Test list items are sanitized."""
        result = sanitize_list(["hello", "  world  ", "<script>"])
        assert result[0] == "hello"
        assert result[1] == "world"
        assert "<script>" not in result[2]
    
    def test_max_items_enforced(self):
        """Test max items is enforced."""
        long_list = ["item"] * 100
        result = sanitize_list(long_list, max_items=10)
        assert len(result) == 10
    
    def test_max_item_length_enforced(self):
        """Test max item length is enforced."""
        result = sanitize_list(["a" * 200], max_item_length=50)
        assert len(result[0]) == 50


class TestSanitizeInteger:
    """Tests for sanitize_integer function."""
    
    def test_valid_integer(self):
        """Test valid integers pass."""
        assert sanitize_integer(50, min_val=0, max_val=100) == 50
    
    def test_clamps_to_min(self):
        """Test integer is clamped to minimum."""
        assert sanitize_integer(-10, min_val=0, max_val=100) == 0
    
    def test_clamps_to_max(self):
        """Test integer is clamped to maximum."""
        assert sanitize_integer(200, min_val=0, max_val=100) == 100
    
    def test_converts_string(self):
        """Test string is converted to integer."""
        assert sanitize_integer("50", min_val=0, max_val=100) == 50
    
    def test_invalid_returns_default(self):
        """Test invalid input returns default."""
        assert sanitize_integer("not a number", default=10) == 10
        assert sanitize_integer(None, default=5) == 5


# ══════════════════════════════════════════════════════════════════════════════
# INJECTION DETECTION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestCheckInjectionAttacks:
    """Tests for injection attack detection."""
    
    def test_detects_sql_injection(self):
        """Test SQL injection patterns are detected."""
        assert check_injection_attacks("'; DROP TABLE users;--") is True
        assert check_injection_attacks("' OR 1=1") is True
        assert check_injection_attacks("UNION SELECT * FROM users") is True
    
    def test_detects_nosql_injection(self):
        """Test NoSQL injection patterns are detected."""
        assert check_injection_attacks('{"$gt": ""}') is True
        assert check_injection_attacks("$where") is True
        assert check_injection_attacks("$or") is True
    
    def test_safe_strings_pass(self):
        """Test safe strings are not flagged."""
        assert check_injection_attacks("hello world") is False
        assert check_injection_attacks("user@email.com") is False
        assert check_injection_attacks("Product Name 123") is False


# ══════════════════════════════════════════════════════════════════════════════
# REQUEST BODY SANITIZATION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestSanitizeRequestBody:
    """Tests for request body sanitization."""
    
    def test_sanitizes_string_values(self):
        """Test string values are sanitized."""
        data = {"name": "  hello  ", "script": "<script>alert(1)</script>"}
        result = sanitize_request_body(data)
        assert result["name"] == "hello"
        assert "<script>" not in result["script"]
    
    def test_sanitizes_nested_dict(self):
        """Test nested dictionaries are sanitized."""
        data = {"outer": {"inner": "<script>bad</script>"}}
        result = sanitize_request_body(data)
        assert "<script>" not in result["outer"]["inner"]
    
    def test_sanitizes_list_values(self):
        """Test list values are sanitized."""
        data = {"items": ["  hello  ", "<script>"]}
        result = sanitize_request_body(data)
        assert result["items"][0] == "hello"
    
    def test_preserves_non_string_values(self):
        """Test non-string values are preserved."""
        data = {"count": 42, "active": True, "ratio": 3.14}
        result = sanitize_request_body(data)
        assert result["count"] == 42
        assert result["active"] is True
        assert result["ratio"] == 3.14


# ══════════════════════════════════════════════════════════════════════════════
# PYDANTIC MODEL TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestSanitizedReportRequest:
    """Tests for SanitizedReportRequest model."""
    
    def test_valid_request(self):
        """Test valid request is accepted."""
        request = SanitizedReportRequest(category="mm_hair", max_pages=3)
        assert request.category == "mm_hair"
        assert request.max_pages == 3
    
    def test_invalid_category_rejected(self):
        """Test invalid category is rejected."""
        with pytest.raises(ValueError):
            SanitizedReportRequest(category="invalid", max_pages=2)
    
    def test_max_pages_clamped(self):
        """Test max_pages is clamped to valid range."""
        request = SanitizedReportRequest(category="mm_hair", max_pages=100)
        assert request.max_pages <= 5


class TestSanitizedRadarScanRequest:
    """Tests for SanitizedRadarScanRequest model."""
    
    def test_valid_request(self):
        """Test valid request is accepted."""
        request = SanitizedRadarScanRequest(
            categories=["mm_hair", "bw_hair"],
            max_signals=100
        )
        assert len(request.categories) == 2
        assert request.max_signals == 100
    
    def test_categories_limited(self):
        """Test categories are limited to max 10."""
        request = SanitizedRadarScanRequest(
            categories=["mm_hair"] * 20,
            max_signals=50
        )
        assert len(request.categories) <= 10
    
    def test_max_signals_clamped(self):
        """Test max_signals is clamped to valid range."""
        request = SanitizedRadarScanRequest(
            categories=["mm_hair"],
            max_signals=1000
        )
        assert request.max_signals <= 200
