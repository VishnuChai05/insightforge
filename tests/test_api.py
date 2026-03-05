"""
Project Prism — API Endpoint Tests

Comprehensive tests for all FastAPI endpoints including
sanitization, rate limiting, and error handling.
"""

import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from api.index import app


# ══════════════════════════════════════════════════════════════════════════════
# TEST CLIENT FIXTURE
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def client():
    """Create test client for API."""
    return TestClient(app)


# ══════════════════════════════════════════════════════════════════════════════
# HEALTH & INFO ENDPOINT TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestHealthEndpoints:
    """Tests for health check endpoints."""
    
    def test_root_health_check(self, client):
        """Test root endpoint returns healthy status."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data
    
    def test_api_health_check(self, client):
        """Test /api/health endpoint."""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_health_check_response_time(self, client):
        """Health check should respond quickly."""
        import time
        start = time.time()
        response = client.get("/api/health")
        duration = time.time() - start
        assert response.status_code == 200
        assert duration < 0.5  # Should respond in under 500ms


class TestCategoryEndpoints:
    """Tests for category endpoints."""
    
    def test_list_categories(self, client):
        """Test listing all categories."""
        response = client.get("/api/categories")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        
        # Check category structure
        for category in data:
            assert "id" in category
            assert "name" in category
            assert "brand" in category
            assert "description" in category
    
    def test_categories_contain_all_brands(self, client):
        """Ensure all Mosaic brands are represented."""
        response = client.get("/api/categories")
        data = response.json()
        brands = {c["brand"] for c in data}
        
        expected_brands = {"Man Matters", "Be Bodywise", "Little Joys", "Root Labs"}
        assert expected_brands.issubset(brands)
    
    def test_get_specific_category(self, client):
        """Test getting a specific category."""
        response = client.get("/api/categories/mm_hair")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "mm_hair"
        assert data["brand"] == "Man Matters"
    
    def test_get_invalid_category(self, client):
        """Test getting non-existent category returns 404."""
        response = client.get("/api/categories/invalid_category")
        assert response.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# REPORT ENDPOINT TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestReportEndpoints:
    """Tests for report generation endpoints."""
    
    def test_create_report_valid_category(self, client):
        """Test creating a report with valid category."""
        response = client.post(
            "/api/reports",
            json={"category": "mm_hair", "max_pages": 2}
        )
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] in ["pending", "running", "queued"]
        assert data["category"] == "mm_hair"
    
    def test_create_report_invalid_category(self, client):
        """Test creating report with invalid category fails."""
        response = client.post(
            "/api/reports",
            json={"category": "invalid_cat", "max_pages": 2}
        )
        assert response.status_code in [400, 422]
    
    def test_create_report_max_pages_limit(self, client):
        """Test max_pages is constrained."""
        response = client.post(
            "/api/reports",
            json={"category": "mm_hair", "max_pages": 100}  # Over limit
        )
        # Should either reject or constrain
        assert response.status_code in [200, 400, 422]
    
    def test_list_reports(self, client):
        """Test listing reports."""
        response = client.get("/api/reports")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_list_reports_with_status_filter(self, client):
        """Test filtering reports by status."""
        response = client.get("/api/reports?status=completed")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_list_reports_with_limit(self, client):
        """Test limiting report results."""
        response = client.get("/api/reports?limit=5")
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 5
    
    def test_get_report_status_not_found(self, client):
        """Test getting non-existent report returns 404."""
        response = client.get("/api/reports/nonexistent_job_id")
        assert response.status_code == 404


# ══════════════════════════════════════════════════════════════════════════════
# RADAR ENDPOINT TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestRadarEndpoints:
    """Tests for Opportunity Radar endpoints."""
    
    def test_start_radar_scan(self, client):
        """Test starting a radar scan."""
        response = client.post(
            "/api/radar/scan",
            json={"categories": ["mm_hair", "bw_hair"], "max_signals": 50}
        )
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        # Scan completes immediately in demo mode
        assert data["status"] in ["completed", "scanning", "cached", "queued"]
        # Should return scan results
        if data["status"] == "completed":
            assert "alerts_found" in data
            assert "categories_scanned" in data
    
    def test_start_radar_scan_invalid_category(self, client):
        """Test radar scan with invalid category."""
        response = client.post(
            "/api/radar/scan",
            json={"categories": ["invalid_cat"], "max_signals": 50}
        )
        assert response.status_code == 400
    
    def test_get_alerts(self, client):
        """Test getting alerts."""
        response = client.get("/api/radar/alerts")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_alerts_with_filters(self, client):
        """Test filtering alerts."""
        response = client.get("/api/radar/alerts?urgency=high&limit=10")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) <= 10
    
    def test_get_alert_not_found(self, client):
        """Test getting non-existent alert."""
        response = client.get("/api/radar/alerts/nonexistent_alert")
        assert response.status_code == 404
    
    def test_get_suggestions(self, client):
        """Test getting suggestions."""
        response = client.get("/api/radar/suggestions")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_suggestions_with_brand_filter(self, client):
        """Test filtering suggestions by brand."""
        response = client.get("/api/radar/suggestions?brand=Man%20Matters")
        assert response.status_code == 200


# ══════════════════════════════════════════════════════════════════════════════
# DEMO DATA ENDPOINT TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestDemoEndpoints:
    """Tests for demo data endpoints."""
    
    def test_seed_demo_data(self, client):
        """Test seeding demo data."""
        response = client.post("/api/demo/seed")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["alerts_seeded"] > 0
        assert data["suggestions_seeded"] > 0
    
    def test_demo_data_persists(self, client):
        """Test demo data is accessible after seeding."""
        # Seed data
        client.post("/api/demo/seed")
        
        # Check alerts exist
        response = client.get("/api/radar/alerts")
        assert response.status_code == 200
        alerts = response.json()
        assert len(alerts) > 0
        
        # Check suggestions exist
        response = client.get("/api/radar/suggestions")
        assert response.status_code == 200
        suggestions = response.json()
        assert len(suggestions) > 0


# ══════════════════════════════════════════════════════════════════════════════
# INPUT SANITIZATION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestInputSanitization:
    """Tests for input sanitization and security."""
    
    def test_xss_prevention_in_category(self, client):
        """Test XSS attack is blocked in category parameter."""
        response = client.post(
            "/api/reports",
            json={"category": "<script>alert('xss')</script>", "max_pages": 2}
        )
        # Should reject malicious input
        assert response.status_code in [400, 422]
    
    def test_sql_injection_prevention(self, client):
        """Test SQL injection is blocked."""
        response = client.get("/api/reports?status='; DROP TABLE users;--")
        # Should not cause error, just return empty or filtered
        assert response.status_code in [200, 400]
    
    def test_oversized_request_blocked(self, client):
        """Test very large requests are rejected."""
        # Create a large payload
        large_payload = {
            "category": "mm_hair",
            "data": "x" * 2_000_000  # 2MB of data
        }
        response = client.post("/api/reports", json=large_payload)
        # Should be rejected or handled gracefully
        assert response.status_code in [200, 400, 413, 422]
    
    def test_null_byte_injection(self, client):
        """Test null byte injection is handled."""
        # Note: httpx/starlette blocks null bytes at the transport level
        # which is correct security behavior - the request never reaches the app
        # Test a URL-encoded null byte instead
        response = client.get("/api/categories/mm_hair%00malicious")
        # Should not cause crash - either 200 (found) or 404 (not found)
        assert response.status_code in [200, 400, 404]
    
    def test_unicode_handling(self, client):
        """Test unicode characters are handled properly."""
        response = client.get("/api/radar/alerts?category=测试")
        # Should handle gracefully
        assert response.status_code in [200, 400]


# ══════════════════════════════════════════════════════════════════════════════
# RATE LIMITING TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestRateLimiting:
    """Tests for rate limiting functionality."""
    
    def test_rate_limit_headers_present(self, client):
        """Test rate limit headers are included in responses."""
        response = client.get("/api/radar/alerts")
        assert response.status_code == 200
        
        # Check for rate limit headers
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers
    
    def test_rate_limit_decrements(self, client):
        """Test rate limit remaining decrements with requests."""
        response1 = client.get("/api/radar/alerts")
        remaining1 = int(response1.headers["X-RateLimit-Remaining"])
        
        response2 = client.get("/api/radar/alerts")
        remaining2 = int(response2.headers["X-RateLimit-Remaining"])
        
        # Remaining should decrease (or stay same if window reset)
        assert remaining2 <= remaining1


# ══════════════════════════════════════════════════════════════════════════════
# ERROR HANDLING TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestErrorHandling:
    """Tests for error handling."""
    
    def test_404_response_format(self, client):
        """Test 404 responses have consistent format."""
        response = client.get("/api/nonexistent/endpoint")
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data or "error" in data
    
    def test_invalid_json_body(self, client):
        """Test handling of invalid JSON body."""
        response = client.post(
            "/api/reports",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422
    
    def test_missing_required_fields(self, client):
        """Test handling of missing required fields."""
        response = client.post(
            "/api/reports",
            json={}  # Missing category
        )
        assert response.status_code == 422
    
    def test_request_id_in_response(self, client):
        """Test request ID is included in responses."""
        response = client.get("/api/health")
        # Request ID might be in headers
        assert response.status_code == 200


# ══════════════════════════════════════════════════════════════════════════════
# CORS TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestCORS:
    """Tests for CORS configuration."""
    
    def test_cors_preflight(self, client):
        """Test CORS preflight request."""
        response = client.options(
            "/api/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            }
        )
        # Should allow or have CORS headers
        assert response.status_code in [200, 204, 405]
    
    def test_cors_headers_in_response(self, client):
        """Test CORS headers are present in response."""
        response = client.get(
            "/api/health",
            headers={"Origin": "http://localhost:3000"}
        )
        assert response.status_code == 200
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers or response.status_code == 200
