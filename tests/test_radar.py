"""
Project Prism — Unit Tests for Radar Module

Tests for signal detection, brand matching, and suggestion generation.
"""

import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from models import (
    BrandFit,
    DataSource,
    ForumSignal,
    MarketingRecommendation,
    MosaicBrand,
    OpportunityAlert,
    OpportunityType,
    PricingRecommendation,
    ProductSuggestion,
    RedditPost,
    ReviewData,
    UrgencyLevel,
)


# ══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def sample_reddit_posts():
    """Sample Reddit posts for testing."""
    return [
        RedditPost(
            subreddit="SkincareAddiction",
            title="Vitamin C serum not working, any alternatives?",
            body="I've been using vitamin C for months but my dark spots aren't fading. Looking for something stronger, maybe with niacinamide. Anyone tried combinations?",
            score=150,
            num_comments=45,
            author="skincare_user",
            created_at=datetime.now(timezone.utc) - timedelta(days=2),
            url="https://reddit.com/r/SkincareAddiction/test1",
            is_comment=False,
        ),
        RedditPost(
            subreddit="HaircareScience",
            title="Hair fall after COVID - need help!",
            body="Experiencing severe hair fall since recovering from COVID. Tried biotin supplements but no improvement. Anyone had luck with minoxidil? Looking for something without side effects.",
            score=200,
            num_comments=80,
            author="hair_help",
            created_at=datetime.now(timezone.utc) - timedelta(days=1),
            url="https://reddit.com/r/HaircareScience/test2",
            is_comment=False,
        ),
        RedditPost(
            subreddit="Supplements",
            title="Best ashwagandha brand in India?",
            body="Looking for a good ashwagandha supplement. I've heard about shilajit as well - any recommendations for energy and stress relief?",
            score=75,
            num_comments=30,
            author="supp_user",
            created_at=datetime.now(timezone.utc) - timedelta(hours=12),
            url="https://reddit.com/r/Supplements/test3",
            is_comment=False,
        ),
    ]


@pytest.fixture
def sample_reviews():
    """Sample e-commerce reviews for testing."""
    return [
        ReviewData(
            source=DataSource.REDDIT,
            product_name="Hair Growth Serum",
            category="mm_hair",
            review_text="Product doesn't work as advertised. Hair fall hasn't reduced even after 3 months. Very disappointed with results. Would not recommend.",
            url="https://reddit.com/test1",
        ),
        ReviewData(
            source=DataSource.TRUSTPILOT,
            product_name="Vitamin C Face Serum",
            category="bw_face",
            review_text="Love this serum! Brightened my skin in just 2 weeks. The niacinamide formula is gentle on sensitive skin.",
            url="https://trustpilot.com/test2",
        ),
        ReviewData(
            source=DataSource.YOUTUBE,
            product_name="Kids Multivitamin Gummies",
            category="lj_kids",
            review_text="My kids love these gummies! Finally a supplement they actually want to take. Wish they had an immunity booster variant too.",
            url="https://youtube.com/test3",
        ),
    ]


@pytest.fixture
def sample_opportunity_alert():
    """Sample opportunity alert for testing."""
    return OpportunityAlert(
        id="test_alert_001",
        title="Post-COVID Hair Fall Solutions",
        opportunity_type=OpportunityType.PAIN_POINT,
        urgency=UrgencyLevel.HIGH,
        affected_category="mm_hair",
        pain_point="Consumers experiencing hair fall post-COVID and dissatisfied with current biotin-only solutions",
        signal_count=15,
        consumer_quotes=[
            "Experiencing severe hair fall since COVID",
            "Biotin alone isn't helping",
            "Looking for something without side effects",
        ],
        keywords=["hair fall", "COVID", "biotin", "minoxidil", "side effects"],
        detected_at=datetime.now(timezone.utc),
        sources=[DataSource.REDDIT],
    )


# ══════════════════════════════════════════════════════════════════════════════
# SIGNAL DETECTOR TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestSignalDetector:
    """Tests for SignalDetector class."""

    def test_import(self):
        """Test SignalDetector can be imported."""
        from radar.signal_detector import SignalDetector
        assert SignalDetector is not None

    def test_instantiation(self):
        """Test SignalDetector can be instantiated."""
        from radar.signal_detector import SignalDetector
        detector = SignalDetector()
        assert detector is not None

    def test_detect_signal_type_pain_point(self):
        """Test pain point detection."""
        from radar.signal_detector import SignalDetector
        detector = SignalDetector()
        
        text = "This product doesn't work at all. I'm really disappointed with the results."
        signal_types = detector.detect_signal_type(text)
        
        # Should return a list of (OpportunityType, keywords) tuples
        assert isinstance(signal_types, list)
        # Pain point patterns should match
        assert len(signal_types) > 0
        assert any(st[0] == OpportunityType.PAIN_POINT for st in signal_types)

    def test_detect_signal_type_ingredient_trend(self):
        """Test ingredient trend detection."""
        from radar.signal_detector import SignalDetector
        detector = SignalDetector()
        
        text = "Has anyone tried products with bakuchiol? Heard it's a natural retinol alternative."
        signal_types = detector.detect_signal_type(text)
        
        # May or may not match patterns - check it returns a list
        assert isinstance(signal_types, list)

    def test_detect_trending_ingredients(self):
        """Test trending ingredient detection."""
        from radar.signal_detector import SignalDetector
        detector = SignalDetector()
        
        text = "Looking for a serum with niacinamide and hyaluronic acid for hydration."
        ingredients = detector.detect_trending_ingredients(text)
        
        assert len(ingredients) > 0
        assert any("niacinamide" in ing.lower() for ing in ingredients)

    def test_calculate_sentiment_score(self):
        """Test sentiment scoring."""
        from radar.signal_detector import SignalDetector
        detector = SignalDetector()
        
        negative_text = "Terrible product, waste of money, very disappointed"
        positive_text = "Great results, love it, highly recommend"
        
        neg_score = detector.calculate_sentiment_score(negative_text)
        pos_score = detector.calculate_sentiment_score(positive_text)
        
        assert neg_score < pos_score

    def test_extract_signals_from_posts(self, sample_reddit_posts):
        """Test signal extraction from posts."""
        from radar.signal_detector import SignalDetector
        detector = SignalDetector()
        
        # Convert to dicts as expected by the method
        posts = [
            {
                "title": p.title,
                "selftext": p.body,
                "score": p.score,
                "created_utc": p.created_at.timestamp() if p.created_at else 0,
                "permalink": p.url,
            }
            for p in sample_reddit_posts
        ]
        
        signals = detector.extract_signals_from_posts(posts)
        
        assert len(signals) > 0
        assert all(isinstance(s, ForumSignal) for s in signals)

    def test_extract_signals_from_reviews(self, sample_reviews):
        """Test signal extraction from reviews."""
        from radar.signal_detector import SignalDetector
        detector = SignalDetector()
        
        signals = detector.extract_signals_from_reviews(sample_reviews)
        
        # Negative reviews should generate signals
        assert isinstance(signals, list)

    def test_cluster_signals(self):
        """Test signal clustering into alerts."""
        from radar.signal_detector import SignalDetector
        detector = SignalDetector()
        
        # Create mock signals
        signals = [
            ForumSignal(
                signal_type=OpportunityType.PAIN_POINT,
                text=f"Hair fall is a big problem #{i}",
                keywords_matched=["hair fall", "problem"],
                sentiment_score=-0.5,
                score=100 + i * 10,
                source=DataSource.REDDIT,
                url=f"https://reddit.com/test{i}",
                created_at=datetime.now(timezone.utc),
            )
            for i in range(5)
        ]
        
        alerts = detector.cluster_signals(signals, min_signals=2)
        
        assert isinstance(alerts, list)


# ══════════════════════════════════════════════════════════════════════════════
# BRAND MATCHER TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestBrandMatcher:
    """Tests for BrandMatcher class."""

    def test_import(self):
        """Test BrandMatcher can be imported."""
        from radar.brand_matcher import BrandMatcher
        assert BrandMatcher is not None

    def test_instantiation(self):
        """Test BrandMatcher can be instantiated."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        assert matcher is not None

    def test_detect_male_demographic(self):
        """Test male demographic detection."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        text = "As a guy, I need help with my beard growth and testosterone levels"
        demo = matcher.detect_target_demographic(text)
        
        assert demo["male"] > demo["female"]
        assert demo["male"] > demo["kids"]

    def test_detect_female_demographic(self):
        """Test female demographic detection."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        text = "Women's hair fall during pregnancy and PCOS is so frustrating"
        demo = matcher.detect_target_demographic(text)
        
        assert demo["female"] > demo["male"]
        assert demo["female"] > demo["kids"]

    def test_detect_kids_demographic(self):
        """Test kids demographic detection."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        text = "Looking for vitamins for my kids. My children are picky eaters."
        demo = matcher.detect_target_demographic(text)
        
        assert demo["kids"] > 0

    def test_keyword_matching(self):
        """Test keyword matching functionality."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        text = "Need help with hair loss and minoxidil treatment for receding hairline"
        keywords = ["hair loss", "minoxidil", "receding hairline"]
        anti_keywords = ["women", "female"]
        
        score, matched = matcher.calculate_keyword_match(text, keywords, anti_keywords)
        
        assert score > 0
        assert len(matched) == 3

    def test_match_to_man_matters(self, sample_opportunity_alert):
        """Test matching male-oriented opportunity to Man Matters."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        # Modify alert for male context
        sample_opportunity_alert.consumer_quotes = [
            "As a man, dealing with hair fall is tough",
            "Looking for treatments for men",
        ]
        sample_opportunity_alert.keywords = ["hair fall", "men", "minoxidil"]
        
        fits = matcher.match_to_brand(sample_opportunity_alert)
        
        assert len(fits) == 4  # All 4 brands
        assert all(isinstance(f, BrandFit) for f in fits)
        # Man Matters should rank high for male hair issues
        assert any(f.brand == MosaicBrand.MAN_MATTERS for f in fits[:2])

    def test_match_to_be_bodywise(self, sample_opportunity_alert):
        """Test matching female-oriented opportunity to Be Bodywise."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        # Modify alert for female context
        sample_opportunity_alert.affected_category = "bw_face"
        sample_opportunity_alert.consumer_quotes = [
            "As a woman, I need skincare for PCOS acne",
            "Looking for vitamin C serum",
        ]
        sample_opportunity_alert.keywords = ["vitamin c serum", "PCOS", "women", "skincare"]
        
        fits = matcher.match_to_brand(sample_opportunity_alert)
        
        # Be Bodywise should rank high for female skincare
        assert any(f.brand == MosaicBrand.BE_BODYWISE for f in fits[:2])

    def test_match_to_little_joys(self, sample_opportunity_alert):
        """Test matching kids-oriented opportunity to Little Joys."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        # Modify alert for kids context
        sample_opportunity_alert.affected_category = "lj_kids"
        sample_opportunity_alert.consumer_quotes = [
            "Looking for vitamins for my children",
            "Kids are picky eaters",
        ]
        sample_opportunity_alert.keywords = ["kids", "children", "vitamins", "gummies"]
        
        fits = matcher.match_to_brand(sample_opportunity_alert)
        
        # Little Joys should rank high for kids products
        little_joys_fit = next((f for f in fits if f.brand == MosaicBrand.LITTLE_JOYS), None)
        assert little_joys_fit is not None
        assert little_joys_fit.fit_score > 50

    def test_match_to_root_labs(self, sample_opportunity_alert):
        """Test matching ayurvedic-oriented opportunity to Root Labs."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        # Modify alert for ayurvedic context
        sample_opportunity_alert.affected_category = "rl_ayurveda"
        sample_opportunity_alert.consumer_quotes = [
            "Looking for natural ashwagandha supplements",
            "Want something with shilajit for energy",
        ]
        sample_opportunity_alert.keywords = ["ashwagandha", "shilajit", "ayurvedic", "natural"]
        
        fits = matcher.match_to_brand(sample_opportunity_alert)
        
        # Root Labs should rank high for ayurvedic products
        root_labs_fit = next((f for f in fits if f.brand == MosaicBrand.ROOT_LABS), None)
        assert root_labs_fit is not None
        assert root_labs_fit.fit_score > 50

    def test_get_best_brand(self, sample_opportunity_alert):
        """Test getting best brand match."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        brand, fit = matcher.get_best_brand(sample_opportunity_alert)
        
        assert brand in MosaicBrand
        assert isinstance(fit, BrandFit)
        assert fit.fit_score > 0

    def test_get_price_range(self):
        """Test price range retrieval."""
        from radar.brand_matcher import BrandMatcher
        matcher = BrandMatcher()
        
        mm_range = matcher.get_price_range(MosaicBrand.MAN_MATTERS)
        lj_range = matcher.get_price_range(MosaicBrand.LITTLE_JOYS)
        
        assert mm_range[0] < mm_range[1]
        assert lj_range[0] < lj_range[1]


# ══════════════════════════════════════════════════════════════════════════════
# SUGGESTION GENERATOR TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestSuggestionGenerator:
    """Tests for SuggestionGenerator class."""

    def test_import(self):
        """Test SuggestionGenerator can be imported."""
        from radar.suggestion_generator import SuggestionGenerator
        assert SuggestionGenerator is not None

    def test_build_product_prompt(self, sample_opportunity_alert):
        """Test product prompt building."""
        from radar.suggestion_generator import SuggestionGenerator
        from radar.brand_matcher import BrandMatcher
        
        # Mock API key for instantiation
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            generator = SuggestionGenerator()
        
        matcher = BrandMatcher()
        _, brand_fit = matcher.get_best_brand(sample_opportunity_alert)
        
        prompt = generator._build_product_prompt(sample_opportunity_alert, brand_fit)
        
        assert sample_opportunity_alert.title in prompt
        assert sample_opportunity_alert.pain_point in prompt
        assert "JSON" in prompt

    def test_build_pricing_prompt(self):
        """Test pricing prompt building."""
        from radar.suggestion_generator import SuggestionGenerator
        from radar.brand_matcher import BrandMatcher
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            generator = SuggestionGenerator()
        
        matcher = BrandMatcher()
        brand_fit = BrandFit(
            brand=MosaicBrand.MAN_MATTERS,
            fit_score=85.0,
            fit_reasons=["Hair category match"],
            category_alignment="mm_hair",
        )
        
        prompt = generator._build_pricing_prompt(
            "Hair Growth Serum",
            "serum",
            brand_fit,
            ["minoxidil", "biotin"],
        )
        
        assert "Hair Growth Serum" in prompt
        assert "JSON" in prompt

    def test_build_marketing_prompt(self):
        """Test marketing prompt building."""
        from radar.suggestion_generator import SuggestionGenerator
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            generator = SuggestionGenerator()
        
        brand_fit = BrandFit(
            brand=MosaicBrand.BE_BODYWISE,
            fit_score=80.0,
            fit_reasons=["Skincare match"],
            category_alignment="bw_face",
        )
        
        prompt = generator._build_marketing_prompt(
            "Vitamin C Glow Serum",
            "Women 25-35",
            ["Natural ingredients", "Fast results"],
            brand_fit,
            "Dark spots and dull skin",
        )
        
        assert "Vitamin C Glow Serum" in prompt
        assert "India" in prompt

    def test_parse_json_response(self):
        """Test JSON parsing from LLM responses."""
        from radar.suggestion_generator import SuggestionGenerator
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            generator = SuggestionGenerator()
        
        # Test plain JSON
        plain_json = '{"name": "Test Product", "price": 999}'
        result = generator._parse_json_response(plain_json)
        assert result["name"] == "Test Product"
        
        # Test markdown wrapped JSON
        markdown_json = '```json\n{"name": "Test Product", "price": 999}\n```'
        result = generator._parse_json_response(markdown_json)
        assert result["name"] == "Test Product"


# ══════════════════════════════════════════════════════════════════════════════
# OPPORTUNITY RADAR TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestOpportunityRadar:
    """Tests for OpportunityRadar class."""

    def test_import(self):
        """Test OpportunityRadar can be imported."""
        from radar.opportunity_radar import OpportunityRadar
        assert OpportunityRadar is not None

    def test_instantiation(self):
        """Test OpportunityRadar can be instantiated."""
        from radar.opportunity_radar import OpportunityRadar
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            radar = OpportunityRadar()
        
        assert radar is not None
        assert radar.signal_detector is not None
        assert radar.brand_matcher is not None
        assert radar.suggestion_generator is not None

    def test_default_categories(self):
        """Test default categories are set correctly."""
        from radar.opportunity_radar import OpportunityRadar
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            radar = OpportunityRadar()
        
        assert "mm_hair" in radar.categories
        assert "bw_face" in radar.categories
        assert "lj_kids" in radar.categories
        assert "rl_ayurveda" in radar.categories

    def test_generate_summary_empty(self):
        """Test summary generation with no alerts."""
        from radar.opportunity_radar import OpportunityRadar
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            radar = OpportunityRadar()
        
        summary = radar._generate_summary([], [])
        
        assert "No significant opportunities" in summary

    def test_generate_summary_with_alerts(self, sample_opportunity_alert):
        """Test summary generation with alerts."""
        from radar.opportunity_radar import OpportunityRadar
        
        with patch.dict('os.environ', {'GROQ_API_KEY': 'test_key'}):
            radar = OpportunityRadar()
        
        summary = radar._generate_summary([sample_opportunity_alert], [])
        
        assert "1 market opportunities" in summary or "Detected 1" in summary


# ══════════════════════════════════════════════════════════════════════════════
# MODEL TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestModels:
    """Tests for Opportunity Radar models."""

    def test_mosaic_brand_enum(self):
        """Test MosaicBrand enum values."""
        assert MosaicBrand.MAN_MATTERS.value == "man_matters"
        assert MosaicBrand.BE_BODYWISE.value == "be_bodywise"
        assert MosaicBrand.LITTLE_JOYS.value == "little_joys"
        assert MosaicBrand.ROOT_LABS.value == "root_labs"

    def test_opportunity_type_enum(self):
        """Test OpportunityType enum values."""
        assert OpportunityType.PAIN_POINT.value == "pain_point"
        assert OpportunityType.INGREDIENT_TREND.value == "ingredient_trend"
        assert OpportunityType.TECH_INNOVATION.value == "tech_innovation"

    def test_urgency_level_enum(self):
        """Test UrgencyLevel enum values."""
        assert UrgencyLevel.LOW.value == "low"
        assert UrgencyLevel.MEDIUM.value == "medium"
        assert UrgencyLevel.HIGH.value == "high"
        assert UrgencyLevel.CRITICAL.value == "critical"

    def test_forum_signal_creation(self):
        """Test ForumSignal model creation."""
        signal = ForumSignal(
            signal_type=OpportunityType.PAIN_POINT,
            text="Product not working as expected",
            keywords_matched=["not working", "disappointed"],
            sentiment_score=-0.7,
            score=100,
            source=DataSource.REDDIT,
            url="https://reddit.com/test",
            created_at=datetime.now(timezone.utc),
        )
        
        assert signal.source == DataSource.REDDIT
        assert signal.signal_type == OpportunityType.PAIN_POINT
        assert signal.sentiment_score < 0

    def test_opportunity_alert_creation(self):
        """Test OpportunityAlert model creation."""
        alert = OpportunityAlert(
            id="alert_001",
            title="Test Opportunity",
            opportunity_type=OpportunityType.PAIN_POINT,
            urgency=UrgencyLevel.HIGH,
            affected_category="mm_hair",
            pain_point="Users experiencing issues",
            signal_count=10,
            consumer_quotes=["Quote 1", "Quote 2"],
            keywords=["keyword1", "keyword2"],
            detected_at=datetime.now(timezone.utc),
            sources=[DataSource.REDDIT],
        )
        
        assert alert.id == "alert_001"
        assert alert.urgency == UrgencyLevel.HIGH
        assert alert.signal_count == 10

    def test_brand_fit_creation(self):
        """Test BrandFit model creation."""
        fit = BrandFit(
            brand=MosaicBrand.MAN_MATTERS,
            fit_score=85.5,
            fit_reasons=["Strong keyword match", "Male demographic"],
            category_alignment="mm_hair",
            target_audience_match=True,
            brand_positioning_match=True,
        )
        
        assert fit.brand == MosaicBrand.MAN_MATTERS
        assert fit.fit_score == 85.5
        assert len(fit.fit_reasons) == 2

    def test_pricing_recommendation_creation(self):
        """Test PricingRecommendation model creation."""
        pricing = PricingRecommendation(
            suggested_mrp_low=599,
            suggested_mrp_high=899,
            pricing_strategy="competitive",
            rationale="Based on competitor analysis",
            competitor_price_range="Brand X at ₹749",
        )
        
        assert pricing.suggested_mrp_low == 599
        assert pricing.suggested_mrp_high == 899
        assert pricing.pricing_strategy == "competitive"

    def test_marketing_recommendation_creation(self):
        """Test MarketingRecommendation model creation."""
        marketing = MarketingRecommendation(
            primary_channel="YouTube",
            secondary_channels=["Google Ads"],
            key_messages=["Transform your hair"],
            influencer_type="micro",
            content_angles=["Before/After", "Testimonials"],
            target_audience="Men 25-40",
        )
        
        assert marketing.primary_channel == "YouTube"
        assert "Google Ads" in marketing.secondary_channels


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
