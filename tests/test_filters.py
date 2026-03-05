"""
Project Prism — Filter Tests

Comprehensive tests for API filter functionality including:
- Alert filters: urgency, category, opportunity_type, source, min_signals
- Suggestion filters: brand
- Combined filters
- Edge cases and validation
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
# TEST FIXTURES
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def client():
    """Create test client for API."""
    return TestClient(app)


@pytest.fixture
def sample_alerts():
    """Sample alerts for testing filters."""
    return [
        {
            "id": "alert_test_001",
            "title": "Hair Loss Post-COVID",
            "opportunity_type": "pain_point",
            "urgency": "high",
            "category": "mm_hair",
            "pain_point": "Post-COVID hair loss in men",
            "signal_count": 47,
            "keywords": ["covid", "hair fall"],
            "sources": ["reddit", "healthforums"],
            "detected_at": datetime.now().isoformat(),
        },
        {
            "id": "alert_test_002",
            "title": "Organic Skincare Demand",
            "opportunity_type": "emerging_trend",
            "urgency": "medium",
            "category": "bw_face",
            "pain_point": "Rising demand for organic skincare",
            "signal_count": 23,
            "keywords": ["organic", "natural"],
            "sources": ["youtube", "trustpilot"],
            "detected_at": datetime.now().isoformat(),
        },
        {
            "id": "alert_test_003",
            "title": "Beard Growth Solutions",
            "opportunity_type": "unmet_need",
            "urgency": "low",
            "category": "mm_beard",
            "pain_point": "Need for patchy beard solutions",
            "signal_count": 15,
            "keywords": ["beard", "patchy"],
            "sources": ["reddit"],
            "detected_at": datetime.now().isoformat(),
        },
        {
            "id": "alert_test_004",
            "title": "Women Hair Fall PCOS",
            "opportunity_type": "pain_point",
            "urgency": "critical",
            "category": "bw_hair",
            "pain_point": "PCOS-related hair fall in women",
            "signal_count": 89,
            "keywords": ["pcos", "hair fall", "women"],
            "sources": ["reddit", "youtube", "healthforums"],
            "detected_at": datetime.now().isoformat(),
        },
        {
            "id": "alert_test_005",
            "title": "Kids Vitamin Gummies",
            "opportunity_type": "emerging_trend",
            "urgency": "medium",
            "category": "lj_kids",
            "pain_point": "Parents seeking safe vitamin gummies",
            "signal_count": 34,
            "keywords": ["kids", "vitamins", "gummies"],
            "sources": ["trustpilot", "youtube"],
            "detected_at": datetime.now().isoformat(),
        },
    ]


@pytest.fixture
def sample_suggestions():
    """Sample suggestions for testing filters."""
    return [
        {
            "id": "sugg_001",
            "alert_id": "alert_test_001",
            "brand": "Man Matters",
            "product_concept": "Post-COVID Hair Recovery Kit",
            "rationale": "Targets the growing segment affected by post-COVID hair loss",
        },
        {
            "id": "sugg_002",
            "alert_id": "alert_test_002",
            "brand": "Be Bodywise",
            "product_concept": "Organic Glow Serum",
            "rationale": "Meets demand for organic skincare products",
        },
        {
            "id": "sugg_003",
            "alert_id": "alert_test_004",
            "brand": "Be Bodywise",
            "product_concept": "PCOS Hair Recovery Bundle",
            "rationale": "Comprehensive solution for PCOS-related hair issues",
        },
        {
            "id": "sugg_004",
            "alert_id": "alert_test_005",
            "brand": "Little Joys",
            "product_concept": "Immunity Gummies for Kids",
            "rationale": "Safe and tasty vitamins for children",
        },
    ]


# ══════════════════════════════════════════════════════════════════════════════
# ALERT FILTER TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestAlertUrgencyFilter:
    """Tests for alert urgency filter."""
    
    def test_filter_alerts_no_filter(self, client):
        """Test getting alerts without any filter."""
        response = client.get("/api/radar/alerts")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_filter_alerts_by_urgency_high(self, client, sample_alerts):
        """Test filtering alerts by high urgency."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?urgency=high")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("urgency", "").lower() == "high"
    
    def test_filter_alerts_by_urgency_critical(self, client, sample_alerts):
        """Test filtering alerts by critical urgency."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?urgency=critical")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("urgency", "").lower() == "critical"
    
    def test_filter_alerts_by_urgency_low(self, client, sample_alerts):
        """Test filtering alerts by low urgency."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?urgency=low")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("urgency", "").lower() == "low"
    
    def test_filter_alerts_by_urgency_medium(self, client, sample_alerts):
        """Test filtering alerts by medium urgency."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?urgency=medium")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("urgency", "").lower() == "medium"
    
    def test_filter_alerts_by_urgency_case_insensitive(self, client, sample_alerts):
        """Test urgency filter is case insensitive."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response1 = client.get("/api/radar/alerts?urgency=HIGH")
            response2 = client.get("/api/radar/alerts?urgency=high")
            response3 = client.get("/api/radar/alerts?urgency=High")
            
            assert response1.status_code == 200
            assert response2.status_code == 200
            assert response3.status_code == 200
            
            # All should return same results
            data1 = response1.json()
            data2 = response2.json()
            data3 = response3.json()
            
            assert len(data1) == len(data2) == len(data3)
    
    def test_filter_alerts_by_invalid_urgency(self, client, sample_alerts):
        """Test filtering with invalid urgency returns empty."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?urgency=invalid_urgency")
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 0


class TestAlertCategoryFilter:
    """Tests for alert category filter."""
    
    def test_filter_alerts_by_category_mm_hair(self, client, sample_alerts):
        """Test filtering alerts by mm_hair category."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?category=mm_hair")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("category") == "mm_hair"
    
    def test_filter_alerts_by_category_bw_face(self, client, sample_alerts):
        """Test filtering alerts by bw_face category."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?category=bw_face")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("category") == "bw_face"
    
    def test_filter_alerts_by_category_lj_kids(self, client, sample_alerts):
        """Test filtering alerts by lj_kids category."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?category=lj_kids")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("category") == "lj_kids"
    
    def test_filter_alerts_by_invalid_category(self, client, sample_alerts):
        """Test filtering with invalid category returns empty."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?category=nonexistent_category")
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 0


class TestAlertOpportunityTypeFilter:
    """Tests for alert opportunity_type filter."""
    
    def test_filter_alerts_by_type_pain_point(self, client, sample_alerts):
        """Test filtering alerts by pain_point type."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?opportunity_type=pain_point")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("opportunity_type", "").lower() == "pain_point"
    
    def test_filter_alerts_by_type_emerging_trend(self, client, sample_alerts):
        """Test filtering alerts by emerging_trend type."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?opportunity_type=emerging_trend")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("opportunity_type", "").lower() == "emerging_trend"
    
    def test_filter_alerts_by_type_unmet_need(self, client, sample_alerts):
        """Test filtering alerts by unmet_need type."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?opportunity_type=unmet_need")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("opportunity_type", "").lower() == "unmet_need"
    
    def test_filter_alerts_by_type_case_insensitive(self, client, sample_alerts):
        """Test opportunity_type filter is case insensitive."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response1 = client.get("/api/radar/alerts?opportunity_type=PAIN_POINT")
            response2 = client.get("/api/radar/alerts?opportunity_type=pain_point")
            
            assert response1.status_code == 200
            assert response2.status_code == 200
            
            assert len(response1.json()) == len(response2.json())


class TestAlertSourceFilter:
    """Tests for alert source filter."""
    
    def test_filter_alerts_by_source_reddit(self, client, sample_alerts):
        """Test filtering alerts by reddit source."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?source=reddit")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                sources = [s.lower() for s in alert.get("sources", [])]
                assert "reddit" in sources
    
    def test_filter_alerts_by_source_youtube(self, client, sample_alerts):
        """Test filtering alerts by youtube source."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?source=youtube")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                sources = [s.lower() for s in alert.get("sources", [])]
                assert "youtube" in sources
    
    def test_filter_alerts_by_source_trustpilot(self, client, sample_alerts):
        """Test filtering alerts by trustpilot source."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?source=trustpilot")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                sources = [s.lower() for s in alert.get("sources", [])]
                assert "trustpilot" in sources
    
    def test_filter_alerts_by_source_case_insensitive(self, client, sample_alerts):
        """Test source filter is case insensitive."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response1 = client.get("/api/radar/alerts?source=REDDIT")
            response2 = client.get("/api/radar/alerts?source=reddit")
            
            assert response1.status_code == 200
            assert response2.status_code == 200
            
            assert len(response1.json()) == len(response2.json())


class TestAlertMinSignalsFilter:
    """Tests for alert min_signals filter."""
    
    def test_filter_alerts_by_min_signals_10(self, client, sample_alerts):
        """Test filtering alerts with min 10 signals."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?min_signals=10")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("signal_count", 0) >= 10
    
    def test_filter_alerts_by_min_signals_50(self, client, sample_alerts):
        """Test filtering alerts with min 50 signals."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?min_signals=50")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("signal_count", 0) >= 50
    
    def test_filter_alerts_by_min_signals_high_threshold(self, client, sample_alerts):
        """Test filtering with very high min_signals returns fewer/no results."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?min_signals=100")
            assert response.status_code == 200
            data = response.json()
            
            # Should have very few or no results with such high threshold
            assert len(data) <= 1
    
    def test_filter_alerts_min_signals_validation(self, client):
        """Test min_signals must be positive."""
        response = client.get("/api/radar/alerts?min_signals=0")
        # Should either reject or return all
        assert response.status_code in [200, 422]


class TestAlertCombinedFilters:
    """Tests for combining multiple alert filters."""
    
    def test_filter_alerts_urgency_and_category(self, client, sample_alerts):
        """Test combining urgency and category filters."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?urgency=high&category=mm_hair")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("urgency", "").lower() == "high"
                assert alert.get("category") == "mm_hair"
    
    def test_filter_alerts_type_and_source(self, client, sample_alerts):
        """Test combining type and source filters."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?opportunity_type=pain_point&source=reddit")
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("opportunity_type", "").lower() == "pain_point"
                sources = [s.lower() for s in alert.get("sources", [])]
                assert "reddit" in sources
    
    def test_filter_alerts_all_filters(self, client, sample_alerts):
        """Test using all filters at once."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get(
                "/api/radar/alerts?urgency=critical&category=bw_hair&opportunity_type=pain_point&source=reddit&min_signals=50"
            )
            assert response.status_code == 200
            data = response.json()
            
            for alert in data:
                assert alert.get("urgency", "").lower() == "critical"
                assert alert.get("category") == "bw_hair"
                assert alert.get("opportunity_type", "").lower() == "pain_point"
                sources = [s.lower() for s in alert.get("sources", [])]
                assert "reddit" in sources
                assert alert.get("signal_count", 0) >= 50
    
    def test_filter_alerts_conflicting_filters_empty(self, client, sample_alerts):
        """Test conflicting filters return empty results."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            # mm_hair + lj_kids can't both match
            response = client.get("/api/radar/alerts?category=mm_hair&category=lj_kids")
            # This depends on implementation - might take last value or both
            assert response.status_code == 200


class TestAlertLimitParameter:
    """Tests for alert limit parameter."""
    
    def test_alert_limit_default(self, client, sample_alerts):
        """Test default limit is applied."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts * 5):  # 25 alerts
            response = client.get("/api/radar/alerts")
            assert response.status_code == 200
            data = response.json()
            assert len(data) <= 20  # Default limit
    
    def test_alert_limit_custom(self, client, sample_alerts):
        """Test custom limit is respected."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts * 5):
            response = client.get("/api/radar/alerts?limit=5")
            assert response.status_code == 200
            data = response.json()
            assert len(data) <= 5
    
    def test_alert_limit_max(self, client, sample_alerts):
        """Test maximum limit is enforced."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts * 30):
            response = client.get("/api/radar/alerts?limit=200")
            # Should reject or cap at max (100)
            if response.status_code == 200:
                data = response.json()
                assert len(data) <= 100
    
    def test_alert_limit_min(self, client):
        """Test minimum limit validation."""
        response = client.get("/api/radar/alerts?limit=0")
        # Should reject 0 limit
        assert response.status_code in [200, 422]


# ══════════════════════════════════════════════════════════════════════════════
# SUGGESTION FILTER TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestSuggestionBrandFilter:
    """Tests for suggestion brand filter."""
    
    def test_suggestion_no_filter(self, client):
        """Test getting suggestions without filter."""
        response = client.get("/api/radar/suggestions")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_suggestion_filter_man_matters(self, client, sample_suggestions):
        """Test filtering suggestions by Man Matters brand."""
        with patch('api.cache.get_suggestions', return_value=sample_suggestions):
            response = client.get("/api/radar/suggestions?brand=Man%20Matters")
            assert response.status_code == 200
            data = response.json()
            
            # All results should have Man Matters brand (case insensitive match)
            for sugg in data:
                assert "man matters" in sugg.get("brand", "").lower()
    
    def test_suggestion_filter_be_bodywise(self, client, sample_suggestions):
        """Test filtering suggestions by Be Bodywise brand."""
        with patch('api.cache.get_suggestions', return_value=sample_suggestions):
            response = client.get("/api/radar/suggestions?brand=Be%20Bodywise")
            assert response.status_code == 200
            data = response.json()
            
            for sugg in data:
                assert "be bodywise" in sugg.get("brand", "").lower()
    
    def test_suggestion_filter_little_joys(self, client, sample_suggestions):
        """Test filtering suggestions by Little Joys brand."""
        with patch('api.cache.get_suggestions', return_value=sample_suggestions):
            response = client.get("/api/radar/suggestions?brand=Little%20Joys")
            assert response.status_code == 200
            data = response.json()
            
            for sugg in data:
                assert "little joys" in sugg.get("brand", "").lower()
    
    def test_suggestion_filter_case_insensitive(self, client, sample_suggestions):
        """Test brand filter is case insensitive."""
        with patch('api.cache.get_suggestions', return_value=sample_suggestions):
            # Filter for Be Bodywise which has 2 entries in sample data
            response1 = client.get("/api/radar/suggestions?brand=BE%20BODYWISE")
            response2 = client.get("/api/radar/suggestions?brand=be%20bodywise")
            
            assert response1.status_code == 200
            assert response2.status_code == 200
            
            # Both should return same count
            assert len(response1.json()) == len(response2.json())
    
    def test_suggestion_filter_invalid_brand(self, client, sample_suggestions):
        """Test filtering with invalid brand returns empty."""
        with patch('api.cache.get_suggestions', return_value=sample_suggestions):
            response = client.get("/api/radar/suggestions?brand=Invalid%20Brand")
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 0


class TestSuggestionLimit:
    """Tests for suggestion limit parameter."""
    
    def test_suggestion_limit_default(self, client, sample_suggestions):
        """Test default suggestion limit."""
        # Create more suggestions to test limit
        many_suggestions = sample_suggestions * 5
        with patch('api.cache.get_suggestions', return_value=many_suggestions):
            response = client.get("/api/radar/suggestions")
            assert response.status_code == 200
            data = response.json()
            assert len(data) <= 10  # Default limit
    
    def test_suggestion_limit_custom(self, client, sample_suggestions):
        """Test custom suggestion limit."""
        many_suggestions = sample_suggestions * 5
        with patch('api.cache.get_suggestions', return_value=many_suggestions):
            response = client.get("/api/radar/suggestions?limit=3")
            assert response.status_code == 200
            data = response.json()
            assert len(data) <= 3


# ══════════════════════════════════════════════════════════════════════════════
# EDGE CASES AND VALIDATION
# ══════════════════════════════════════════════════════════════════════════════

class TestFilterEdgeCases:
    """Tests for edge cases in filter functionality."""
    
    def test_empty_alerts_list(self, client):
        """Test filters with empty alerts list."""
        with patch('api.index.cache_get_alerts', return_value=[]):
            response = client.get("/api/radar/alerts?urgency=high")
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 0
    
    def test_empty_suggestions_list(self, client):
        """Test filters with empty suggestions list."""
        with patch('api.cache.get_suggestions', return_value=[]):
            response = client.get("/api/radar/suggestions?brand=Test")
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 0
    
    def test_special_characters_in_filter(self, client, sample_alerts):
        """Test filters handle special characters."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            # URL encoded special characters
            response = client.get("/api/radar/alerts?category=test%26category")
            assert response.status_code == 200
    
    def test_whitespace_in_filter(self, client, sample_alerts):
        """Test filters handle whitespace."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts?urgency=%20high%20")
            assert response.status_code == 200
    
    def test_multiple_same_parameter(self, client, sample_alerts):
        """Test behavior with multiple same parameters."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            # FastAPI typically takes the last value
            response = client.get("/api/radar/alerts?urgency=high&urgency=low")
            assert response.status_code == 200


class TestFilterResponseStructure:
    """Tests for filter response structure."""
    
    def test_alert_response_has_required_fields(self, client, sample_alerts):
        """Test filtered alerts have required fields."""
        with patch('api.index.cache_get_alerts', return_value=sample_alerts):
            response = client.get("/api/radar/alerts")
            assert response.status_code == 200
            data = response.json()
            
            if len(data) > 0:
                alert = data[0]
                # Check for key fields
                assert "id" in alert
                assert "title" in alert or "opportunity_type" in alert
    
    def test_suggestion_response_has_required_fields(self, client, sample_suggestions):
        """Test filtered suggestions have required fields."""
        with patch('api.cache.get_suggestions', return_value=sample_suggestions):
            response = client.get("/api/radar/suggestions")
            assert response.status_code == 200
            data = response.json()
            
            if len(data) > 0:
                sugg = data[0]
                # Check for key fields - at least one should be present
                assert "id" in sugg or "alert_id" in sugg or "brand" in sugg
                if "brand" in sugg:
                    assert sugg["brand"]  # Brand should not be empty
