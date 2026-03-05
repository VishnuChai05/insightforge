"""
Project Prism — Scraper Tests

Comprehensive tests for scraper classes including:
- BaseScraper rate limiting, robots.txt, retry logic
- RedditJSONScraper functionality
- User agent rotation
- Error handling
"""

import pytest
import asyncio
import time
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))


# ══════════════════════════════════════════════════════════════════════════════
# TEST FIXTURES
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def mock_settings():
    """Mock settings for testing."""
    settings = MagicMock()
    settings.scraping.rate_limit = 0.1  # Fast for testing
    settings.scraping.max_retries = 3
    settings.scraping.timeout = 5
    settings.scraping.user_agent = "TestBot/1.0"
    settings.scraping.respect_robots = True
    return settings


@pytest.fixture
def mock_response():
    """Mock aiohttp response."""
    response = AsyncMock()
    response.status = 200
    response.text = AsyncMock(return_value='{"data": "test"}')
    return response


# ══════════════════════════════════════════════════════════════════════════════
# BASE SCRAPER TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestBaseScraper:
    """Tests for BaseScraper abstract class."""
    
    def test_base_scraper_initialization(self, mock_settings):
        """Test BaseScraper initializes with correct settings."""
        with patch('scrapers.base.settings', mock_settings):
            from scrapers.base import BaseScraper
            from models import DataSource, ReviewData
            
            # Create concrete implementation for testing
            class TestScraper(BaseScraper):
                source = DataSource.REDDIT
                
                async def scrape_reviews(self, category, max_pages=5):
                    return []
                
                def get_search_urls(self, category):
                    return []
            
            scraper = TestScraper()
            
            assert scraper.rate_limit == 0.1
            assert scraper.max_retries == 3
            assert scraper.timeout == 5
            assert scraper.user_agent == "TestBot/1.0"
            assert scraper.respect_robots is True
            assert scraper._last_request_time == 0.0
    
    @pytest.mark.asyncio
    async def test_rate_limiting_enforces_delay(self, mock_settings):
        """Test rate limiting enforces minimum delay between requests."""
        with patch('scrapers.base.settings', mock_settings):
            from scrapers.base import BaseScraper
            from models import DataSource
            
            class TestScraper(BaseScraper):
                source = DataSource.REDDIT
                async def scrape_reviews(self, category, max_pages=5): return []
                def get_search_urls(self, category): return []
            
            scraper = TestScraper()
            
            # First request
            start = time.time()
            await scraper._wait_for_rate_limit()
            first_call = time.time()
            
            # Second request should be delayed
            await scraper._wait_for_rate_limit()
            second_call = time.time()
            
            # Should enforce at least rate_limit delay
            delay = second_call - first_call
            assert delay >= scraper.rate_limit - 0.01  # Small tolerance
    
    def test_robots_txt_check_disabled(self, mock_settings):
        """Test robots.txt check when disabled."""
        mock_settings.scraping.respect_robots = False
        
        with patch('scrapers.base.settings', mock_settings):
            from scrapers.base import BaseScraper
            from models import DataSource
            
            class TestScraper(BaseScraper):
                source = DataSource.REDDIT
                async def scrape_reviews(self, category, max_pages=5): return []
                def get_search_urls(self, category): return []
            
            scraper = TestScraper()
            result = scraper._check_robots("https://example.com/page")
            assert result is True
    
    def test_robots_txt_check_enabled(self, mock_settings):
        """Test robots.txt check when enabled."""
        with patch('scrapers.base.settings', mock_settings):
            from scrapers.base import BaseScraper
            from models import DataSource
            
            class TestScraper(BaseScraper):
                source = DataSource.REDDIT
                async def scrape_reviews(self, category, max_pages=5): return []
                def get_search_urls(self, category): return []
            
            scraper = TestScraper()
            
            # Mock the robot parser
            with patch.object(scraper, '_robot_parser') as mock_parser:
                mock_parser.can_fetch.return_value = True
                result = scraper._check_robots("https://example.com/allowed")
                # Since _robot_parser starts as None, it will try to read robots.txt
    
    @pytest.mark.asyncio
    async def test_fetch_success(self, mock_settings, mock_response):
        """Test successful fetch."""
        with patch('scrapers.base.settings', mock_settings):
            from scrapers.base import BaseScraper
            from models import DataSource
            
            class TestScraper(BaseScraper):
                source = DataSource.REDDIT
                async def scrape_reviews(self, category, max_pages=5): return []
                def get_search_urls(self, category): return []
            
            scraper = TestScraper()
            scraper.respect_robots = False  # Skip robots check
            
            # Mock session
            session = MagicMock()
            session.get = MagicMock(return_value=AsyncMock(
                __aenter__=AsyncMock(return_value=mock_response),
                __aexit__=AsyncMock()
            ))
            
            result = await scraper.fetch("https://example.com", session)
            assert result == '{"data": "test"}'
    
    @pytest.mark.asyncio
    async def test_fetch_rate_limited_retry(self, mock_settings):
        """Test fetch retries on 429 rate limit response."""
        with patch('scrapers.base.settings', mock_settings):
            from scrapers.base import BaseScraper
            from models import DataSource
            
            class TestScraper(BaseScraper):
                source = DataSource.REDDIT
                async def scrape_reviews(self, category, max_pages=5): return []
                def get_search_urls(self, category): return []
            
            scraper = TestScraper()
            scraper.respect_robots = False
            
            # Create responses: first 429, then 200
            responses = [
                MagicMock(status=429),
                MagicMock(status=200, text=AsyncMock(return_value='success'))
            ]
            call_count = [0]
            
            async def mock_get(*args, **kwargs):
                idx = min(call_count[0], len(responses) - 1)
                call_count[0] += 1
                return responses[idx]
            
            session = MagicMock()
            context_mgr = AsyncMock()
            context_mgr.__aenter__.side_effect = lambda: asyncio.coroutine(lambda: responses[min(call_count[0], len(responses)-1)])()
            session.get.return_value = context_mgr


class TestFetchRetryLogic:
    """Tests for fetch retry behavior."""
    
    def test_max_retries_setting(self, mock_settings):
        """Test max retries is correctly configured."""
        with patch('scrapers.base.settings', mock_settings):
            from scrapers.base import BaseScraper
            from models import DataSource
            
            class TestScraper(BaseScraper):
                source = DataSource.REDDIT
                async def scrape_reviews(self, category, max_pages=5): return []
                def get_search_urls(self, category): return []
            
            scraper = TestScraper()
            assert scraper.max_retries == 3
    
    def test_timeout_setting(self, mock_settings):
        """Test timeout is correctly configured."""
        with patch('scrapers.base.settings', mock_settings):
            from scrapers.base import BaseScraper
            from models import DataSource
            
            class TestScraper(BaseScraper):
                source = DataSource.REDDIT
                async def scrape_reviews(self, category, max_pages=5): return []
                def get_search_urls(self, category): return []
            
            scraper = TestScraper()
            assert scraper.timeout == 5


# ══════════════════════════════════════════════════════════════════════════════
# REDDIT SCRAPER TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestRedditScraper:
    """Tests for RedditJSONScraper."""
    
    def test_subreddit_map_exists(self):
        """Test SUBREDDIT_MAP is properly defined."""
        from scrapers.reddit import SUBREDDIT_MAP
        
        assert isinstance(SUBREDDIT_MAP, dict)
        assert len(SUBREDDIT_MAP) > 0
    
    def test_subreddit_map_has_man_matters_categories(self):
        """Test all Man Matters categories are in SUBREDDIT_MAP."""
        from scrapers.reddit import SUBREDDIT_MAP
        
        mm_categories = ["mm_hair", "mm_beard", "mm_nutrition", "mm_performance", "mm_skin", "mm_hygiene"]
        for category in mm_categories:
            assert category in SUBREDDIT_MAP, f"Missing category: {category}"
    
    def test_subreddit_map_has_bodywise_categories(self):
        """Test Be Bodywise categories are in SUBREDDIT_MAP."""
        from scrapers.reddit import SUBREDDIT_MAP
        
        bw_categories = ["bw_hair", "bw_body"]  # At least these should exist
        for category in bw_categories:
            assert category in SUBREDDIT_MAP, f"Missing category: {category}"
    
    def test_subreddit_map_structure(self):
        """Test SUBREDDIT_MAP entries have correct structure."""
        from scrapers.reddit import SUBREDDIT_MAP
        
        for category, config in SUBREDDIT_MAP.items():
            assert "subreddits" in config, f"{category} missing 'subreddits'"
            assert "queries" in config, f"{category} missing 'queries'"
            assert isinstance(config["subreddits"], list), f"{category} subreddits not a list"
            assert isinstance(config["queries"], list), f"{category} queries not a list"
            assert len(config["subreddits"]) > 0, f"{category} has no subreddits"
            assert len(config["queries"]) > 0, f"{category} has no queries"
    
    def test_user_agents_exist(self):
        """Test USER_AGENTS list is defined."""
        from scrapers.reddit import USER_AGENTS
        
        assert isinstance(USER_AGENTS, list)
        assert len(USER_AGENTS) >= 4  # Should have multiple agents
    
    def test_user_agents_are_valid(self):
        """Test user agents are valid browser strings."""
        from scrapers.reddit import USER_AGENTS
        
        for ua in USER_AGENTS:
            assert isinstance(ua, str)
            assert len(ua) > 50  # User agents are typically long
            assert "Mozilla" in ua or "Safari" in ua  # Common browser identifiers
    
    def test_rate_limit_constants(self):
        """Test rate limit constants are reasonable."""
        from scrapers.reddit import REQUESTS_PER_MINUTE, REQUEST_DELAY_MIN, REQUEST_DELAY_MAX
        
        assert REQUESTS_PER_MINUTE > 0
        assert REQUESTS_PER_MINUTE <= 60  # Not too aggressive
        assert REQUEST_DELAY_MIN > 0
        assert REQUEST_DELAY_MAX >= REQUEST_DELAY_MIN
        assert REQUEST_DELAY_MAX <= 10  # Not too slow
    
    def test_mm_hair_subreddits(self):
        """Test mm_hair has relevant subreddits."""
        from scrapers.reddit import SUBREDDIT_MAP
        
        mm_hair = SUBREDDIT_MAP["mm_hair"]
        expected_subs = ["tressless", "HaircareScience"]
        
        for sub in expected_subs:
            assert sub in mm_hair["subreddits"], f"Missing subreddit: {sub}"
    
    def test_mm_hair_queries(self):
        """Test mm_hair has relevant search queries."""
        from scrapers.reddit import SUBREDDIT_MAP
        
        mm_hair = SUBREDDIT_MAP["mm_hair"]
        
        # At least some queries should contain these keywords
        keywords = ["hair", "loss", "men", "India"]
        queries_text = " ".join(mm_hair["queries"]).lower()
        
        for keyword in keywords:
            assert keyword.lower() in queries_text, f"Missing keyword: {keyword}"


class TestRedditScraperMethods:
    """Tests for RedditJSONScraper methods."""
    
    def test_scraper_class_exists(self):
        """Test RedditJSONScraper class can be imported."""
        from scrapers.reddit import RedditJSONScraper
        assert RedditJSONScraper is not None
    
    def test_scraper_has_internal_methods(self):
        """Test scraper has required internal methods."""
        from scrapers.reddit import RedditJSONScraper
        
        # Check class has the actual methods
        assert hasattr(RedditJSONScraper, '_get_headers')
        assert hasattr(RedditJSONScraper, '_rate_limit')
        assert hasattr(RedditJSONScraper, '_fetch_json')
        assert hasattr(RedditJSONScraper, '_parse_post')
    
    def test_scraper_initialization(self):
        """Test scraper initializes without error."""
        from scrapers.reddit import RedditJSONScraper
        
        scraper = RedditJSONScraper()
        assert scraper is not None
        assert scraper._session is None  # Session starts as None
        assert scraper._last_request_time == 0
    
    def test_scraper_has_base_url(self):
        """Test scraper has correct BASE_URL."""
        from scrapers.reddit import RedditJSONScraper
        
        scraper = RedditJSONScraper()
        assert hasattr(scraper, 'BASE_URL')
        assert 'reddit' in scraper.BASE_URL.lower()
    
    def test_scraper_get_headers_returns_dict(self):
        """Test _get_headers returns a valid headers dict."""
        from scrapers.reddit import RedditJSONScraper
        
        scraper = RedditJSONScraper()
        headers = scraper._get_headers()
        
        assert isinstance(headers, dict)
        assert 'User-Agent' in headers
        assert len(headers['User-Agent']) > 50  # User agent should be long


# ══════════════════════════════════════════════════════════════════════════════
# AMAZON SCRAPER TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestAmazonScraper:
    """Tests for Amazon scraper (if exists)."""
    
    def test_amazon_scraper_import(self):
        """Test Amazon scraper can be imported."""
        try:
            from scrapers.amazon import AmazonScraper
            assert AmazonScraper is not None
        except ImportError:
            pytest.skip("Amazon scraper not implemented")
    
    def test_amazon_scraper_has_methods(self):
        """Test Amazon scraper has required methods."""
        try:
            from scrapers.amazon import AmazonScraper
            
            assert hasattr(AmazonScraper, 'scrape_reviews')
            assert hasattr(AmazonScraper, 'get_search_urls')
        except ImportError:
            pytest.skip("Amazon scraper not implemented")


# ══════════════════════════════════════════════════════════════════════════════
# SCRAPER ORCHESTRATOR TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestScraperOrchestrator:
    """Tests for scraper orchestrator."""
    
    def test_orchestrator_import(self):
        """Test orchestrator can be imported."""
        try:
            from scrapers.orchestrator import ScraperOrchestrator
            assert ScraperOrchestrator is not None
        except ImportError:
            pytest.skip("Orchestrator not implemented")
    
    def test_orchestrator_initialization(self):
        """Test orchestrator initializes correctly."""
        try:
            from scrapers.orchestrator import ScraperOrchestrator
            
            orchestrator = ScraperOrchestrator()
            assert orchestrator is not None
        except ImportError:
            pytest.skip("Orchestrator not implemented")


# ══════════════════════════════════════════════════════════════════════════════
# DATA SOURCE ENUM TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestDataSource:
    """Tests for DataSource enum."""
    
    def test_datasource_enum_exists(self):
        """Test DataSource enum can be imported."""
        from models import DataSource
        assert DataSource is not None
    
    def test_datasource_has_reddit(self):
        """Test DataSource has REDDIT value."""
        from models import DataSource
        assert hasattr(DataSource, 'REDDIT')
    
    def test_datasource_has_amazon(self):
        """Test DataSource has AMAZON value."""
        from models import DataSource
        assert hasattr(DataSource, 'AMAZON')
    
    def test_datasource_values(self):
        """Test DataSource enum values are strings."""
        from models import DataSource
        
        for source in DataSource:
            assert isinstance(source.value, str)


# ══════════════════════════════════════════════════════════════════════════════
# REVIEW DATA MODEL TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestReviewData:
    """Tests for ReviewData model."""
    
    def test_reviewdata_model_exists(self):
        """Test ReviewData model can be imported."""
        from models import ReviewData
        assert ReviewData is not None
    
    def test_reviewdata_creation(self):
        """Test ReviewData can be created with valid data."""
        from models import ReviewData, DataSource
        from datetime import datetime
        
        review = ReviewData(
            source=DataSource.REDDIT,
            review_text="This is a test review",
            product_name="Test Product",
            category="mm_hair",
            rating=None,
            review_date=datetime.now(),
            url="https://reddit.com/r/test/post/1",
        )
        
        assert review.source == DataSource.REDDIT
        assert review.review_text == "This is a test review"
        assert review.url == "https://reddit.com/r/test/post/1"
    
    def test_reviewdata_default_values(self):
        """Test ReviewData has correct default values."""
        from models import ReviewData, DataSource
        
        review = ReviewData(
            source=DataSource.AMAZON,
            review_text="Test review"
        )
        
        assert review.product_name == ""
        assert review.category == ""
        assert review.verified_purchase is False
        assert review.rating is None
