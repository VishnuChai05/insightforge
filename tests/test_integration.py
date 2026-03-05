"""
Project Prism — Integration Tests

Tests for full pipeline integration and component interactions.
"""

import pytest
import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from models import (
    DataSource,
    ForumSignal,
    MosaicBrand,
    OpportunityAlert,
    OpportunityRadarReport,
    OpportunityType,
    ProductSuggestion,
    ReviewData,
    UrgencyLevel,
)


# ══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def mock_reddit_response():
    """Mock Reddit API response data."""
    return [
        ReviewData(
            source=DataSource.REDDIT,
            product_name="",
            category="mm_hair",
            review_text="I've been experiencing severe hair fall for months. Tried biotin but no luck. Looking for minoxidil alternatives without side effects.",
            url="https://reddit.com/r/test/1",
        ),
        ReviewData(
            source=DataSource.REDDIT,
            product_name="",
            category="bw_face",
            review_text="My vitamin C serum is leaving my skin dry. Any recommendations for hydrating serums with niacinamide?",
            url="https://reddit.com/r/test/2",
        ),
        ReviewData(
            source=DataSource.REDDIT,
            product_name="",
            category="rl_ayurveda",
            review_text="Started taking ashwagandha and shilajit combo - feeling more energetic! Best ayurvedic supplements I've tried.",
            url="https://reddit.com/r/test/3",
        ),
    ]


@pytest.fixture
def mock_groq_response():
    """Mock Groq LLM response."""
    return {
        "choices": [
            {
                "message": {
                    "content": '{"product_name": "HairRevive Pro", "product_format": "serum", "key_ingredients": ["redensyl", "procapil", "biotin"], "differentiators": ["No side effects", "Clinically tested"], "target_segment": "Men 25-40 with hair fall", "problem_solved": "Hair fall without minoxidil side effects", "estimated_development_time_months": 6, "confidence_score": 0.85}'
                }
            }
        ]
    }


# ══════════════════════════════════════════════════════════════════════════════
# RADAR PIPELINE INTEGRATION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestRadarPipelineIntegration:
    """Integration tests for the Opportunity Radar pipeline."""

    @pytest.mark.asyncio
    async def test_signal_to_alert_flow(self):
        """Test flow from raw signals to opportunity alerts."""
        from radar.signal_detector import SignalDetector
        
        detector = SignalDetector()
        
        # Create mock posts
        posts = [
            {
                "title": "Hair fall problem getting worse",
                "selftext": "I'm really frustrated with my hair loss. Nothing seems to work. Tried everything from biotin to oils.",
                "score": 150,
                "created_utc": datetime.now(timezone.utc).timestamp(),
                "permalink": "/r/test/post1",
            },
            {
                "title": "Hair fall after stress",
                "selftext": "Stress-induced hair fall is ruining my confidence. Looking for solutions that actually work.",
                "score": 200,
                "created_utc": datetime.now(timezone.utc).timestamp(),
                "permalink": "/r/test/post2",
            },
            {
                "title": "Minoxidil side effects concern",
                "selftext": "Want to try minoxidil but worried about side effects. Any natural alternatives?",
                "score": 300,
                "created_utc": datetime.now(timezone.utc).timestamp(),
                "permalink": "/r/test/post3",
            },
        ]
        
        # Extract signals
        signals = detector.extract_signals_from_posts(posts)
        
        assert len(signals) > 0
        assert all(isinstance(s, ForumSignal) for s in signals)
        
        # Cluster signals
        alerts = detector.cluster_signals(signals, min_cluster_size=1)
        
        assert len(alerts) > 0
        assert all(isinstance(a, OpportunityAlert) for a in alerts)

    @pytest.mark.asyncio
    async def test_alert_to_brand_match_flow(self):
        """Test flow from opportunity alert to brand matching."""
        from radar.signal_detector import SignalDetector
        from radar.brand_matcher import BrandMatcher
        
        detector = SignalDetector()
        matcher = BrandMatcher()
        
        # Create alert manually
        alert = OpportunityAlert(
            id="integration_test_001",
            title="Men seeking hair fall solutions",
            opportunity_type=OpportunityType.PAIN_POINT,
            urgency=UrgencyLevel.HIGH,
            affected_category="mm_hair",
            pain_point="Men frustrated with ineffective hair fall treatments",
            signal_count=10,
            consumer_quotes=["Hair loss is ruining my confidence", "Need something that works"],
            keywords=["hair fall", "men", "minoxidil", "biotin"],
            detected_at=datetime.now(timezone.utc),
            sources=[DataSource.REDDIT],
        )
        
        # Match to brands
        fits = matcher.match_to_brand(alert)
        
        assert len(fits) == 4  # All 4 Mosaic brands
        
        # Man Matters should rank high for male hair issues
        top_brands = [f.brand for f in fits[:2]]
        assert MosaicBrand.MAN_MATTERS in top_brands or fits[0].fit_score > 50

    @pytest.mark.asyncio
    async def test_full_radar_pipeline_mocked(self, mock_reddit_response, mock_groq_response):
        """Test full radar pipeline with mocked external services."""
        from radar.opportunity_radar import OpportunityRadar
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            radar = OpportunityRadar()
        
        # Mock Reddit scraper
        radar.reddit_scraper.scrape = AsyncMock(return_value=mock_reddit_response)
        
        # Test detect_opportunities
        alerts = await radar.detect_opportunities(reviews=mock_reddit_response)
        
        # Should detect some opportunities
        assert isinstance(alerts, list)

    @pytest.mark.asyncio
    async def test_radar_report_structure(self):
        """Test OpportunityRadarReport structure and fields."""
        from radar.opportunity_radar import OpportunityRadar
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            radar = OpportunityRadar()
        
        # Create mock report
        report = OpportunityRadarReport(
            report_id="test_report_001",
            generated_at=datetime.now(timezone.utc),
            period="Last 7 days",
            total_signals_analyzed=25,
            opportunities_detected=5,
            high_priority_count=2,
            alerts=[],
            suggestions=[],
        )
        
        assert report.report_id == "test_report_001"
        assert report.total_signals_analyzed == 25
        assert report.opportunities_detected == 5


# ══════════════════════════════════════════════════════════════════════════════
# SCRAPER INTEGRATION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestScraperIntegration:
    """Integration tests for scrapers."""

    def test_reddit_scraper_import(self):
        """Test RedditJSONScraper can be imported."""
        from scrapers.reddit import RedditJSONScraper
        assert RedditJSONScraper is not None

    def test_reddit_scraper_instantiation(self):
        """Test RedditJSONScraper can be instantiated."""
        from scrapers.reddit import RedditJSONScraper
        scraper = RedditJSONScraper()
        assert scraper is not None

    def test_category_mapping_exists(self):
        """Test that category mappings exist for Mosaic brands."""
        from scrapers.reddit import SUBREDDIT_MAP
        from scrapers.amazon import CATEGORY_KEYWORDS
        
        mosaic_categories = [
            "mm_hair", "mm_beard", "mm_nutrition", "mm_performance",
            "bw_hair", "bw_face", "bw_health",
            "lj_kids",
            "rl_ayurveda",
        ]
        
        for cat in mosaic_categories:
            assert cat in SUBREDDIT_MAP, f"Missing Reddit mapping for {cat}"
            assert cat in CATEGORY_KEYWORDS, f"Missing Amazon mapping for {cat}"


# ══════════════════════════════════════════════════════════════════════════════
# MODEL INTEGRATION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestModelIntegration:
    """Tests for model integrations."""

    def test_data_source_compatibility(self):
        """Test DataSource enum works across modules."""
        from models import DataSource
        from radar.signal_detector import SignalDetector
        
        detector = SignalDetector()
        
        signal = ForumSignal(
            signal_id="test",
            signal_type=OpportunityType.PAIN_POINT,
            text="Test",
            keywords=["test"],
            sentiment_score=-0.5,
            engagement_score=100,
            source=DataSource.REDDIT,
            url="https://test.com",
            detected_at=datetime.now(timezone.utc),
        )
        
        assert signal.source == DataSource.REDDIT

    def test_review_data_to_signal(self):
        """Test ReviewData can be processed by SignalDetector."""
        from radar.signal_detector import SignalDetector
        
        detector = SignalDetector()
        
        reviews = [
            ReviewData(
                source=DataSource.AMAZON,
                product_name="Hair Oil",
                category="mm_hair",
                review_text="This product doesn't work at all. My hair fall got worse after using it.",
                url="https://amazon.in/test",
            ),
        ]
        
        signals = detector.extract_signals_from_reviews(reviews)
        
        # Should extract negative signal
        assert isinstance(signals, list)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN PIPELINE INTEGRATION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestMainPipelineIntegration:
    """Tests for integration with main Project Prism pipeline."""

    def test_imports_from_main(self):
        """Test that main pipeline components can be imported."""
        from main import ProjectPrismPipeline
        assert ProjectPrismPipeline is not None

    def test_pipeline_instantiation(self):
        """Test main pipeline can be instantiated."""
        from main import ProjectPrismPipeline
        pipeline = ProjectPrismPipeline()
        assert pipeline is not None

    def test_radar_can_use_pipeline_components(self):
        """Test radar can work with pipeline components."""
        from main import ProjectPrismPipeline
        from radar.opportunity_radar import OpportunityRadar
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            radar = OpportunityRadar()
        
        pipeline = ProjectPrismPipeline()
        
        # Both should have access to NLP and analysis capabilities
        assert hasattr(pipeline, 'nlp_engine')
        assert hasattr(pipeline, 'market_analyzer')
        assert hasattr(radar, 'signal_detector')


# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURATION TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestConfiguration:
    """Tests for configuration integration."""

    def test_settings_import(self):
        """Test settings can be imported."""
        from config.settings import settings
        assert settings is not None

    def test_default_categories_include_mosaic(self):
        """Test default categories include Mosaic brand categories."""
        from config.settings import settings
        
        expected_categories = ["mm_hair", "bw_face", "lj_kids", "rl_ayurveda"]
        
        for cat in expected_categories:
            assert cat in settings.default_categories, f"Missing category {cat}"

    def test_groq_settings(self):
        """Test Groq LLM settings are configured."""
        from config.settings import settings
        
        assert hasattr(settings, 'groq')
        assert settings.groq.model is not None


# ══════════════════════════════════════════════════════════════════════════════
# ERROR HANDLING TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestErrorHandling:
    """Tests for error handling across components."""

    @pytest.mark.asyncio
    async def test_radar_handles_empty_reviews(self):
        """Test radar handles empty review list gracefully."""
        from radar.opportunity_radar import OpportunityRadar
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            radar = OpportunityRadar()
        
        alerts = await radar.detect_opportunities(reviews=[])
        
        assert alerts == []

    @pytest.mark.asyncio
    async def test_radar_handles_empty_alerts(self):
        """Test radar handles empty alert list gracefully."""
        from radar.opportunity_radar import OpportunityRadar
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            radar = OpportunityRadar()
        
        suggestions = await radar.generate_suggestions([])
        
        assert suggestions == []

    def test_signal_detector_handles_malformed_posts(self):
        """Test signal detector handles malformed posts."""
        from radar.signal_detector import SignalDetector
        
        detector = SignalDetector()
        
        # Malformed posts missing expected fields
        malformed_posts = [
            {},  # Empty
            {"title": None},  # None title
            {"selftext": 123},  # Wrong type
        ]
        
        # Should not raise exception
        signals = detector.extract_signals_from_posts(malformed_posts)
        
        assert isinstance(signals, list)

    def test_brand_matcher_handles_empty_alert(self):
        """Test brand matcher handles alert with minimal data."""
        from radar.brand_matcher import BrandMatcher
        
        matcher = BrandMatcher()
        
        minimal_alert = OpportunityAlert(
            id="minimal",
            title="",
            opportunity_type=OpportunityType.PAIN_POINT,
            urgency=UrgencyLevel.LOW,
            affected_category="",
            pain_point="",
            signal_count=0,
            consumer_quotes=[],
            keywords=[],
            detected_at=datetime.now(timezone.utc),
            sources=[],
        )
        
        # Should not raise exception
        fits = matcher.match_to_brand(minimal_alert)
        
        assert len(fits) == 4


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
