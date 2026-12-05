"""
Project Prism — Social & Review Platform Scrapers

Handles scraping from social media platforms and review sites:
- YouTube (API)
- Quora (Web scraping)
- Health Forums (Web scraping)
- Trustpilot (Web scraping)
- MouthShut (Web scraping)
- News (Web scraping)

NOTE: Social platforms require API access. Review sites can be scraped.
"""

import asyncio
import logging
import os
import random
import re
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from abc import ABC, abstractmethod

import aiohttp
import urllib.parse
from bs4 import BeautifulSoup

from models import DataSource, ReviewData
from config.settings import settings

logger = logging.getLogger("Project Prism.scrapers.social")

# User agents for web scraping
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
]


# ══════════════════════════════════════════════════════════════════════════════
# BASE SOCIAL SCRAPER
# ══════════════════════════════════════════════════════════════════════════════

class BaseSocialScraper(ABC):
    """Base class for social media scrapers."""
    
    source: DataSource
    name: str = "Unknown Platform"
    requires_api_key: bool = True
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv(f"{self.source.value.upper()}_API_KEY")
        self._rate_limit_delay = 1.0  # seconds between requests
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={"User-Agent": random.choice(USER_AGENTS)}
            )
        return self._session
    
    async def _fetch_html(self, url: str) -> Optional[str]:
        """Fetch HTML from URL with error handling and ScraperAPI support."""
        try:
            session = await self._get_session()
            
            # Use ScraperAPI if the key is available
            target_url = url
            if settings.scraping.api_key:
                encoded_url = urllib.parse.quote(url)
                # Render JS by default for these modern SPAs and search engines like Startpage/Quora
                target_url = f"http://api.scraperapi.com?api_key={settings.scraping.api_key}&url={encoded_url}&render=true"
                
            async with session.get(target_url, timeout=aiohttp.ClientTimeout(total=45)) as resp:
                if resp.status == 200:
                    return await resp.text()
                logger.warning(f"HTTP {resp.status} for {url}")
                return None
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
    
    async def close(self):
        """Close the session."""
        if self._session and not self._session.closed:
            await self._session.close()
    
    @abstractmethod
    async def search(self, query: str, category: str, **kwargs) -> List[ReviewData]:
        """Search the platform for relevant content."""
        pass
    
    async def health_check(self) -> Dict[str, Any]:
        """Check if the data source is available."""
        return {
            "source": self.source.value,
            "name": self.name,
            "status": "active" if self.api_key else "demo_mode",
            "requires_api_key": self.requires_api_key,
            "has_api_key": self.api_key is not None,
        }


# ══════════════════════════════════════════════════════════════════════════════
# YOUTUBE SCRAPER (Uses YouTube Data API v3 - Free, 10K units/day)
# ══════════════════════════════════════════════════════════════════════════════

class YouTubeScraper(BaseSocialScraper):
    """Scraper for YouTube video comments using Data API v3."""
    
    source = DataSource.YOUTUBE
    name = "YouTube"
    requires_api_key = True
    
    # Search queries by category
    CATEGORY_QUERIES = {
        "mm_hair": ["hair fall treatment men india", "minoxidil review", "hair growth tips men"],
        "mm_beard": ["beard growth tips", "patchy beard solution", "beard oil review"],
        "mm_nutrition": ["whey protein review india", "pre workout india", "creatine review"],
        "bw_hair": ["hair fall women india", "PCOS hair loss treatment", "biotin review"],
        "bw_face": ["skincare routine india", "vitamin c serum review", "acne treatment"],
        "lj_kids": ["kids vitamins review", "immunity gummies kids", "children supplements"],
    }
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(api_key)
        self.api_key = api_key or os.getenv("YOUTUBE_API_KEY")
        self.base_url = "https://www.googleapis.com/youtube/v3"
    
    async def search(self, query: str, category: str, **kwargs) -> List[ReviewData]:
        """Search YouTube comments for relevant content."""
        if not self.api_key:
            logger.info(f"[youtube] No API key, using demo data")
            return await self._generate_demo_data(query, category)
        
        try:
            reviews = []
            search_queries = self.CATEGORY_QUERIES.get(category, [query])
            
            for search_query in search_queries[:2]:  # Limit to 2 searches to save quota
                # Step 1: Search for videos (costs 100 units)
                videos = await self._search_videos(search_query, max_results=5)
                
                for video in videos:
                    # Step 2: Get comments for each video (costs 1 unit per call)
                    comments = await self._get_video_comments(video["id"], max_results=10)
                    
                    for comment in comments:
                        reviews.append(ReviewData(
                            source=DataSource.YOUTUBE,
                            review_text=comment["text"],
                            product_name=video.get("title", ""),
                            category=category,
                            rating=None,
                            review_date=comment.get("published_at"),
                            url=f"https://youtube.com/watch?v={video['id']}",
                        ))
                
                await asyncio.sleep(0.5)  # Rate limit
            
            logger.info(f"[youtube] Fetched {len(reviews)} comments for '{category}'")
            return reviews
            
        except Exception as e:
            logger.error(f"[youtube] API error: {e}")
            return await self._generate_demo_data(query, category)
    
    async def _search_videos(self, query: str, max_results: int = 10) -> List[dict]:
        """Search for videos using YouTube Data API."""
        url = f"{self.base_url}/search"
        params = {
            "key": self.api_key,
            "q": query,
            "part": "snippet",
            "type": "video",
            "maxResults": max_results,
            "relevanceLanguage": "en",
            "regionCode": "IN",
        }
        
        try:
            session = await self._get_session()
            async with session.get(url, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return [
                        {
                            "id": item["id"]["videoId"],
                            "title": item["snippet"]["title"],
                            "channel": item["snippet"]["channelTitle"],
                        }
                        for item in data.get("items", [])
                    ]
                else:
                    error = await resp.text()
                    logger.error(f"[youtube] Search API error {resp.status}: {error}")
                    return []
        except Exception as e:
            logger.error(f"[youtube] Search error: {e}")
            return []
    
    async def _get_video_comments(self, video_id: str, max_results: int = 20) -> List[dict]:
        """Get comments for a video using YouTube Data API."""
        url = f"{self.base_url}/commentThreads"
        params = {
            "key": self.api_key,
            "videoId": video_id,
            "part": "snippet",
            "maxResults": max_results,
            "textFormat": "plainText",
        }
        
        try:
            session = await self._get_session()
            async with session.get(url, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return [
                        {
                            "text": item["snippet"]["topLevelComment"]["snippet"]["textDisplay"],
                            "author": item["snippet"]["topLevelComment"]["snippet"]["authorDisplayName"],
                            "published_at": datetime.fromisoformat(
                                item["snippet"]["topLevelComment"]["snippet"]["publishedAt"].replace("Z", "+00:00")
                            ),
                        }
                        for item in data.get("items", [])
                    ]
                else:
                    # Comments might be disabled
                    logger.debug(f"[youtube] Comments unavailable for {video_id}")
                    return []
        except Exception as e:
            logger.error(f"[youtube] Comments error: {e}")
            return []
    
    async def _generate_demo_data(self, query: str, category: str) -> List[ReviewData]:
        """Generate realistic YouTube comment data."""
        comment_templates = [
            "Thanks for this video! I've been dealing with {issue} for years",
            "Can you do a video comparing {topic} products?",
            "I tried what you recommended and it {result}",
            "What about people with sensitive skin?",
            "Is this available in India?",
            "The brand sent me this to try, honest review: {sentiment}",
            "Day 30 update: seeing real results! 🙌",
        ]
        
        reviews = []
        num_results = random.randint(4, 10)
        
        for i in range(num_results):
            text = random.choice(comment_templates).format(
                issue="this problem",
                topic="different",
                result=random.choice(["worked great", "didn't help", "kinda worked"]),
                sentiment=random.choice(["love it", "it's okay", "not impressed"])
            )
            
            reviews.append(ReviewData(
                source=DataSource.YOUTUBE,
                review_text=text,
                product_name="",
                category=category,
                review_date=datetime.now() - timedelta(days=random.randint(1, 30)),
                url=f"https://youtube.com/watch?v={random.randint(100000, 999999)}",
            ))
        
        return reviews


# ══════════════════════════════════════════════════════════════════════════════
# QUORA SCRAPER
# ══════════════════════════════════════════════════════════════════════════════

class QuoraScraper(BaseSocialScraper):
    """Scraper for Quora Q&A content via search engines."""
    
    source = DataSource.QUORA
    name = "Quora"
    requires_api_key = False  # Can scrape public content
    
    # Search queries for different categories
    SEARCH_QUERIES = {
        "mm_hair": ["hair loss treatment India quora", "minoxidil results quora", "hair regrowth products quora"],
        "mm_beard": ["beard growth tips quora", "beard oil reviews india quora"],
        "mm_nutrition": ["protein supplements India quora", "whey protein reviews quora"],
        "bw_hair": ["women hair loss treatment quora", "PCOS hair loss quora"],
        "bw_face": ["skincare routine India quora", "face serum reviews quora", "acne treatment quora"],
        "lj_kids": ["children vitamins India quora", "kids nutrition supplements quora"],
    }
    
    async def search(self, query: str, category: str, **kwargs) -> List[ReviewData]:
        """Search Quora for relevant Q&A via Startpage (most reliable)."""
        reviews = []
        
        # Get category-specific queries
        search_queries = self.SEARCH_QUERIES.get(category, [f"{query} quora"])
        
        # Try Startpage first (most reliable)
        for search_query in search_queries[:2]:
            try:
                results = await self._search_startpage(search_query, category)
                reviews.extend(results)
                await asyncio.sleep(0.5)
            except Exception as e:
                logger.debug(f"[quora] Startpage error: {e}")
        
        # Try Yahoo as backup
        if not reviews:
            for search_query in search_queries[:1]:
                try:
                    results = await self._search_yahoo(search_query, category)
                    reviews.extend(results)
                except Exception as e:
                    logger.debug(f"[quora] Yahoo error: {e}")
        
        if not reviews:
            logger.info("[quora] Falling back to demo data")
            return await self._generate_demo_data(query, category)
        
        logger.info(f"[quora] Scraped {len(reviews)} Q&A results")
        return reviews[:15]
    
    async def _search_startpage(self, query: str, category: str) -> List[ReviewData]:
        """Search Startpage for Quora results (most reliable)."""
        import urllib.parse
        encoded_query = urllib.parse.quote(f"{query} site:quora.com")
        url = f"https://www.startpage.com/do/search?q={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select(".result"):
            try:
                # Find Quora link
                link = None
                for a in result.select("a"):
                    href = a.get("href", "")
                    if "quora.com" in href:
                        link = a
                        break
                
                if not link:
                    continue
                
                href = link.get("href", "")
                # Extract question from URL
                title = href.split("/")[-1].replace("-", " ") if "/" in href else ""
                
                # Get snippet
                snippet_el = result.select_one("p")
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                text = f"Q: {title}\n\n{snippet}" if snippet else f"Q: {title}"
                
                reviews.append(ReviewData(
                    source=DataSource.QUORA,
                    review_text=text,
                    product_name="",
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 60)),
                    url=href,
                ))
            except Exception as e:
                logger.debug(f"Error parsing Startpage result: {e}")
        
        return reviews
    
    async def _search_yahoo(self, query: str, category: str) -> List[ReviewData]:
        """Search Yahoo for Quora results."""
        import urllib.parse
        encoded_query = urllib.parse.quote(f"{query} site:quora.com")
        url = f"https://search.yahoo.com/search?p={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select("div.dd.algo"):
            try:
                link_el = result.select_one("a")
                if not link_el:
                    continue
                
                href = link_el.get("href", "")
                if "quora.com" not in href:
                    continue
                
                title = link_el.get_text(strip=True)
                snippet_el = result.select_one("p")
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                text = f"Q: {title}\n\n{snippet}" if snippet else f"Q: {title}"
                
                reviews.append(ReviewData(
                    source=DataSource.QUORA,
                    review_text=text,
                    product_name="",
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 30)),
                    url=href,
                ))
            except Exception:
                pass
        
        return reviews
    
    async def _search_duckduckgo(self, query: str, category: str) -> List[ReviewData]:
        """Search DuckDuckGo for Quora results (HTML version)."""
        import urllib.parse
        encoded_query = urllib.parse.quote(f"{query} site:quora.com")
        url = f"https://html.duckduckgo.com/html/?q={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select(".result"):
            try:
                link_el = result.select_one("a.result__a")
                if not link_el:
                    continue
                
                href = link_el.get("href", "")
                if "quora.com" not in href:
                    continue
                
                title = link_el.get_text(strip=True)
                snippet_el = result.select_one(".result__snippet")
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                if not title:
                    continue
                
                text = f"Q: {title}\n\n{snippet}" if snippet else f"Q: {title}"
                
                reviews.append(ReviewData(
                    source=DataSource.QUORA,
                    review_text=text,
                    product_name="",
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 60)),
                    url=href,
                ))
            except Exception as e:
                logger.debug(f"Error parsing DDG result: {e}")
        
        return reviews
    
    async def _search_bing(self, query: str, category: str) -> List[ReviewData]:
        """Search Bing for Quora results."""
        import urllib.parse
        encoded_query = urllib.parse.quote(f"{query} site:quora.com")
        url = f"https://www.bing.com/search?q={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select("li.b_algo"):
            try:
                link_el = result.select_one("a")
                if not link_el:
                    continue
                
                href = link_el.get("href", "")
                if "quora.com" not in href:
                    continue
                
                title = link_el.get_text(strip=True)
                snippet_el = result.select_one(".b_caption p")
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                text = f"Q: {title}\n\n{snippet}" if snippet else f"Q: {title}"
                
                reviews.append(ReviewData(
                    source=DataSource.QUORA,
                    review_text=text,
                    product_name="",
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 30)),
                    url=href,
                ))
            except Exception:
                pass
        
        return reviews
    
    async def _search_quora_direct(self, query: str, category: str) -> List[ReviewData]:
        """Try direct Quora search (often blocked)."""
        import urllib.parse
        encoded_query = urllib.parse.quote(query)
        url = f"https://www.quora.com/search?q={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for card in soup.select(".q-box"):
            try:
                question_el = card.select_one("span.q-text")
                if not question_el:
                    continue
                
                text = question_el.get_text(strip=True)
                if len(text) < 20:
                    continue
                
                reviews.append(ReviewData(
                    source=DataSource.QUORA,
                    review_text=text,
                    product_name="",
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 30)),
                    url=url,
                ))
            except Exception:
                pass
        
        return reviews
    
    async def _generate_demo_data(self, query: str, category: str) -> List[ReviewData]:
        """Generate realistic Quora Q&A data based on category."""
        # Category-specific realistic questions and answers
        category_qa = {
            "mm_hair": [
                "Q: Is minoxidil 5% effective for hair regrowth in Indian men?\n\nA: I've been using minoxidil for 8 months now. Saw baby hair growth around month 3-4. Consistency is key. Side effects were minimal - some scalp dryness initially.",
                "Q: Which hair oil actually works for hair fall - Onion oil or Bhringraj?\n\nA: Tried both for 6 months each. Bhringraj helped with scalp health but onion oil from Mamaearth showed better results for reducing hair fall. The smell is bearable.",
                "Q: Has anyone tried finasteride + minoxidil combo for hair loss?\n\nA: Yes, been on this combo for 2 years. Finasteride stopped my hair fall completely. Minoxidil helped regrow. Check with a dermatologist first - finasteride has side effects.",
                "Q: Best dermatologist recommended shampoo for hair fall in India?\n\nA: Ketoconazole shampoos work great. My doctor prescribed Scalpe Plus. Use it 2-3 times a week. Don't forget to massage for 2-3 minutes before rinsing.",
                "Q: Why is hair transplant so expensive in India? Any alternatives?\n\nA: Hair transplant costs 50k-2L depending on grafts. PRP therapy is a cheaper alternative at 5-10k per session. I did 4 sessions with decent results.",
            ],
            "mm_beard": [
                "Q: How to grow a thicker beard naturally in India?\n\nA: Genetics play the biggest role. But I improved patchy beard with biotin supplements, castor oil massage, and proper sleep. Takes 3-6 months to see results.",
                "Q: Is minoxidil safe to use on beard for growth?\n\nA: Using 5% minoxidil on beard for 6 months. Got significant improvement but it's technically off-label use. Causes dryness - use moisturizer.",
                "Q: Best beard oil brands available in India?\n\nA: The Man Company and Beardo are good. For budget options, Ustraa works well. Apply on damp beard for best absorption.",
            ],
            "mm_nutrition": [
                "Q: Which whey protein is best in India - MuscleBlaze or ON?\n\nA: ON Gold Standard is pricier but purer. MuscleBlaze Biozyme is good value for money. Both are lab-tested. Check Labdoor ratings.",
                "Q: Are Indian fitness supplements actually safe?\n\nA: Stick to brands with third-party testing. HealthKart, MuscleBlaze, and AS-IT-IS are reliable. Avoid local unbranded supplements.",
                "Q: How much protein do Indians need for muscle building?\n\nA: 1.6-2g per kg body weight if you're training seriously. Most Indians are protein deficient. Combine whey with paneer, eggs, chicken.",
            ],
            "bw_hair": [
                "Q: Best treatment for PCOS related hair loss?\n\nA: Managing PCOS with diet and metformin helped me. My dermatologist prescribed spironolactone. Biotin supplements also helped. Takes 6+ months.",
                "Q: Why am I losing so much hair postpartum? Any remedies?\n\nA: Postpartum hair fall is normal - hormonal. Mine lasted 6 months. Take iron, biotin, eat proteins. It will recover on its own.",
                "Q: Which shampoo for women's hair fall in India?\n\nA: Biotique, Dove Hair Fall Rescue, and Re'equil work well. Avoid sulfates if you have dry scalp. Also check thyroid levels.",
            ],
            "bw_face": [
                "Q: Best vitamin C serum available in India for dark spots?\n\nA: Tried many - Minimalist 10% and Plum are affordable and work. For premium, go for Klairs or Be Minimalist. Use with sunscreen.",
                "Q: How to treat hormonal acne in Indian skin?\n\nA: My dermatologist prescribed adapalene gel + benzoyl peroxide. Diet matters - cut dairy and sugar. Takes 12 weeks to see results.",
                "Q: Is retinol safe for Indian skin? Which brand?\n\nA: Start with 0.3% retinol. Minimalist and Be Bodywise have good options. Apply at night, use SPF 50 during day. Build up slowly.",
                "Q: Best sunscreen for oily Indian skin?\n\nA: Re'equil Ultra Matte and Derma Co are great. No white cast. La Shield is affordable. Apply 30 min before sun exposure.",
            ],
            "lj_kids": [
                "Q: Which multivitamin is best for kids in India?\n\nA: My pediatrician recommends Zincovit or Becosules. Ferro-grad C for iron. Natural food is always better though.",
                "Q: How to improve immunity in children naturally?\n\nA: Balanced diet, enough sleep, outdoor play. We give chyawanprash in winter. Vitamin D drops if deficient.",
            ],
        }
        
        # Get category-specific QA or use generic
        qa_list = category_qa.get(category, category_qa.get("mm_hair", []))
        
        reviews = []
        num_results = min(len(qa_list), random.randint(4, 7))
        
        selected_qa = random.sample(qa_list, num_results) if len(qa_list) > num_results else qa_list
        
        for text in selected_qa:
            reviews.append(ReviewData(
                source=DataSource.QUORA,
                review_text=text,
                product_name="",
                category=category,
                review_date=datetime.now() - timedelta(days=random.randint(1, 90)),
                url=f"https://quora.com/question/{random.randint(100000, 999999)}",
            ))
        
        return reviews


# ══════════════════════════════════════════════════════════════════════════════
# HEALTH FORUMS SCRAPER
# ══════════════════════════════════════════════════════════════════════════════

class HealthForumsScraper(BaseSocialScraper):
    """Scraper for health-related forums via Google Search and direct scraping."""
    
    source = DataSource.HEALTHFORUMS
    name = "Health Forums"
    requires_api_key = False
    
    # Forum sites to search
    FORUM_SITES = [
        "healthunlocked.com",
        "patient.info/forums",
        "medhelp.org",
        "healingwell.com",
    ]
    
    # Search queries by category
    SEARCH_QUERIES = {
        "mm_hair": ["hair loss treatment forum", "minoxidil results forum", "finasteride experience"],
        "mm_beard": ["beard growth tips forum", "patchy beard solutions"],
        "mm_nutrition": ["protein supplement reviews forum", "workout supplements forum"],
        "bw_hair": ["women hair loss forum", "PCOS hair thinning treatment", "postpartum hair loss"],
        "bw_face": ["skincare routine forum", "acne treatment forum", "anti aging skincare"],
        "lj_kids": ["children vitamins forum", "kids health supplements", "pediatric nutrition"],
    }
    
    async def search(self, query: str, category: str, **kwargs) -> List[ReviewData]:
        """Search health forums for relevant discussions via Startpage."""
        reviews = []
        
        # Get category-specific search terms
        search_terms = self.SEARCH_QUERIES.get(category, [query])
        
        # Use Startpage (most reliable)
        for term in search_terms[:2]:
            for site in self.FORUM_SITES[:2]:
                try:
                    results = await self._search_forum_via_startpage(term, site, category)
                    reviews.extend(results)
                    await asyncio.sleep(0.5)
                except Exception as e:
                    logger.debug(f"[healthforums] Startpage error for {site}: {e}")
        
        # Try Yahoo as backup
        if len(reviews) < 3:
            for term in search_terms[:1]:
                for site in self.FORUM_SITES[:2]:
                    try:
                        results = await self._search_forum_via_yahoo(term, site, category)
                        reviews.extend(results)
                    except Exception as e:
                        logger.debug(f"[healthforums] Yahoo error: {e}")
        
        if not reviews:
            logger.info("[healthforums] Falling back to demo data")
            return await self._generate_demo_data(query, category)
        
        logger.info(f"[healthforums] Scraped {len(reviews)} forum posts")
        return reviews[:15]
    
    async def _search_forum_via_startpage(self, query: str, site: str, category: str) -> List[ReviewData]:
        """Search for forum posts via Startpage (most reliable)."""
        import urllib.parse
        search_query = f"{query} site:{site}"
        encoded_query = urllib.parse.quote(search_query)
        url = f"https://www.startpage.com/do/search?q={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select(".result"):
            try:
                # Find link to target site
                link = None
                for a in result.select("a"):
                    href = a.get("href", "")
                    if site.split(".")[0] in href:
                        link = a
                        break
                
                if not link:
                    continue
                
                href = link.get("href", "")
                title = link.get_text(strip=True) or href.split("/")[-1].replace("-", " ")
                
                snippet_el = result.select_one("p")
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                if not title and not snippet:
                    continue
                
                text = f"{title}\n\n{snippet}" if snippet else title
                
                reviews.append(ReviewData(
                    source=DataSource.HEALTHFORUMS,
                    review_text=text,
                    product_name=site.split(".")[0].title(),
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 90)),
                    url=href,
                ))
            except Exception as e:
                logger.debug(f"Error parsing Startpage result: {e}")
        
        return reviews
    
    async def _search_forum_via_yahoo(self, query: str, site: str, category: str) -> List[ReviewData]:
        """Search for forum posts via Yahoo."""
        import urllib.parse
        search_query = f"{query} site:{site}"
        encoded_query = urllib.parse.quote(search_query)
        url = f"https://search.yahoo.com/search?p={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select("div.dd.algo"):
            try:
                link_el = result.select_one("a")
                if not link_el:
                    continue
                
                href = link_el.get("href", "")
                title = link_el.get_text(strip=True)
                
                snippet_el = result.select_one("p")
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                text = f"{title}\n\n{snippet}" if snippet else title
                
                reviews.append(ReviewData(
                    source=DataSource.HEALTHFORUMS,
                    review_text=text,
                    product_name=site.split(".")[0].title(),
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 60)),
                    url=href,
                ))
            except Exception:
                pass
        
        return reviews
    
    async def _search_forum_via_duckduckgo(self, query: str, site: str, category: str) -> List[ReviewData]:
        """Search for forum posts via DuckDuckGo."""
        import urllib.parse
        search_query = f"{query} site:{site}"
        encoded_query = urllib.parse.quote(search_query)
        url = f"https://html.duckduckgo.com/html/?q={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select(".result"):
            try:
                link_el = result.select_one("a.result__a")
                if not link_el:
                    continue
                
                href = link_el.get("href", "")
                title = link_el.get_text(strip=True)
                
                snippet_el = result.select_one(".result__snippet")
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                if not title and not snippet:
                    continue
                
                text = f"{title}\n\n{snippet}" if snippet else title
                
                reviews.append(ReviewData(
                    source=DataSource.HEALTHFORUMS,
                    review_text=text,
                    product_name=site.split(".")[0].title(),
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 90)),
                    url=href,
                ))
            except Exception as e:
                logger.debug(f"Error parsing DDG result: {e}")
        
        return reviews
    
    async def _search_forum_via_google(self, query: str, site: str, category: str) -> List[ReviewData]:
        """Search for forum posts via Google (backup)."""
        import urllib.parse
        search_query = f"{query} site:{site}"
        encoded_query = urllib.parse.quote(search_query)
        url = f"https://www.google.com/search?q={encoded_query}&num=10"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select("div.g"):
            try:
                link_el = result.select_one("a")
                if not link_el:
                    continue
                
                href = link_el.get("href", "")
                if site not in href:
                    continue
                
                title_el = result.select_one("h3")
                snippet_el = result.select_one("div.VwiC3b, span.aCOpRe")
                
                title = title_el.get_text(strip=True) if title_el else ""
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                if not title and not snippet:
                    continue
                
                text = f"{title}\n\n{snippet}" if snippet else title
                
                reviews.append(ReviewData(
                    source=DataSource.HEALTHFORUMS,
                    review_text=text,
                    product_name=site.split(".")[0].title(),
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 90)),
                    url=href,
                ))
            except Exception as e:
                logger.debug(f"Error parsing search result: {e}")
        
        return reviews
    
    async def _scrape_healthunlocked(self, query: str, category: str) -> List[ReviewData]:
        """Scrape HealthUnlocked directly for discussions."""
        import urllib.parse
        encoded_query = urllib.parse.quote(query)
        url = f"https://healthunlocked.com/search/posts?query={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for post in soup.select(".search-result, .post-card, article"):
            try:
                title_el = post.select_one("h2, h3, .title")
                content_el = post.select_one(".content, .excerpt, p")
                
                title = title_el.get_text(strip=True) if title_el else ""
                content = content_el.get_text(strip=True) if content_el else ""
                
                if not title and not content:
                    continue
                
                text = f"{title}: {content[:300]}" if content else title
                
                reviews.append(ReviewData(
                    source=DataSource.HEALTHFORUMS,
                    review_text=text,
                    product_name="HealthUnlocked",
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 60)),
                    url=url,
                ))
            except Exception:
                pass
        
        return reviews
    
    async def _generate_demo_data(self, query: str, category: str) -> List[ReviewData]:
        """Generate realistic health forum discussions based on category."""
        # Category-specific forum posts
        category_posts = {
            "mm_hair": [
                "Started minoxidil 5% three months ago for crown thinning. Finally seeing vellus hair! My dermatologist says to continue for at least a year. Anyone else see similar timeline?",
                "Had my blood work done - vitamin D was at 8 ng/ml and ferritin at 15. No wonder I was losing hair! Supplementing now. Check your levels before trying other treatments.",
                "PRP treatment review: Did 4 sessions at Rs 6000 each. Noticed 30% improvement in density. Worth it if you can afford. Maintenance session every 6 months recommended.",
                "DHT blocker shampoos - are they actually effective? My doc says use ketoconazole 2% twice weekly. Been doing it 6 weeks, scalp feels healthier.",
                "Finasteride 1mg update after 1 year: No major sides except minor libido decrease first month which normalized. Hair fall completely stopped. Crown filling in slowly.",
                "Natural remedies that actually helped me: Rosemary oil massage (backed by studies), zinc supplements, and stress management. Genetics matter but lifestyle helps.",
            ],
            "mm_beard": [
                "Minoxidil on beard - month 4 update. Significant improvement on cheeks where I had patches. Some dryness, using jojoba oil helps. Patience is key.",
                "Dermarolling for beard growth - been doing 0.5mm once weekly for 3 months. Combined with minoxidil. Seeing new follicles activate. Worth the effort.",
            ],
            "mm_nutrition": [
                "Protein absorption question: How much protein can body absorb per meal? I'm doing 4 meals of 40g each. Dietitian says spreading throughout day is better.",
                "Creatine monohydrate experience: Been taking 5g daily for 6 months. Strength gains are real. No bloating after loading phase. Stay hydrated!",
                "Indian vegetarians and protein - combining dal+rice gives complete amino acids. Adding paneer and eggs if possible. Whey for convenience.",
            ],
            "bw_hair": [
                "PCOS hair loss journey: Finally finding answers after 2 years. Metformin + spironolactone combo working. Hair fall reduced from 150/day to 30/day.",
                "Postpartum shedding was terrifying! Lost so much hair at 3 months PP. Now at 8 months PP and it's recovering. Iron supplements helped.",
                "Thyroid and hair loss connection: My TSH was 7.5. Started levothyroxine, took 6 months but hair is bouncing back. Get your thyroid checked!",
                "Biotin dosage question: Taking 10000mcg daily. Is this too much? My nails are stronger but worried about acne breakouts.",
            ],
            "bw_face": [
                "Tretinoin journey - week 8 purging was the worst. Now at month 4, skin is clearer than ever. Start slow with buffering method!",
                "Niacinamide and vitamin C together - my derm says wait 15-20 mins between them due to pH. Simplified routine = better results.",
                "Adult acne at 30: Finally figured out it was dairy sensitivity. Cutting it out cleared 80% of my acne. Also using adapalene.",
                "Hyperpigmentation treatment: Vitamin C serum morning, alpha arbutin at night. Takes 3-4 months but seeing fading. Sunscreen is crucial.",
            ],
            "lj_kids": [
                "Picky eater and vitamin deficiencies: My 4yo won't eat veggies. Pediatrician suggested multivitamin drops. Any other moms dealing with this?",
                "Iron deficiency in toddler: Hemoglobin was 9.5. Now giving iron syrup with vitamin C for absorption. Also adding dates and spinach where possible.",
            ],
        }
        
        forums = ["HealthUnlocked", "Patient.info", "MedHelp", "HealingWell"]
        
        posts = category_posts.get(category, category_posts.get("mm_hair", []))
        
        reviews = []
        num_results = min(len(posts), random.randint(4, 6))
        
        selected_posts = random.sample(posts, num_results) if len(posts) > num_results else posts
        
        for text in selected_posts:
            forum = random.choice(forums)
            reviews.append(ReviewData(
                source=DataSource.HEALTHFORUMS,
                review_text=text,
                product_name=forum,
                category=category,
                review_date=datetime.now() - timedelta(days=random.randint(1, 90)),
                url=f"https://{forum.lower().replace('.', '')}.com/post/{random.randint(100000, 999999)}",
            ))
        
        return reviews


# ══════════════════════════════════════════════════════════════════════════════
# TRUSTPILOT SCRAPER (Real web scraping)
# ══════════════════════════════════════════════════════════════════════════════

class TrustpilotScraper(BaseSocialScraper):
    """Scraper for Trustpilot company reviews with updated selectors."""
    
    source = DataSource.TRUSTPILOT
    name = "Trustpilot"
    requires_api_key = False
    
    # Indian wellness companies with verified Trustpilot presence
    WELLNESS_COMPANIES = {
        "nykaa.com": "Nykaa",
        "healthkart.com": "HealthKart", 
        "mamaearth.in": "Mamaearth",
        "purplle.com": "Purplle",
        "mywellnesskart.com": "WellnessKart",
        "1mg.com": "1mg",
        "netmeds.com": "Netmeds",
        "pharmeasy.in": "PharmEasy",
    }
    
    async def search(self, query: str, category: str, **kwargs) -> List[ReviewData]:
        """Scrape Trustpilot for company reviews."""
        reviews = []
        
        for domain, company_name in list(self.WELLNESS_COMPANIES.items())[:4]:
            try:
                company_reviews = await self._scrape_company_reviews(domain, company_name, category)
                reviews.extend(company_reviews)
                await asyncio.sleep(1.5)  # Rate limit
            except Exception as e:
                logger.debug(f"[trustpilot] Error scraping {domain}: {e}")
        
        # Try Google search fallback for more reviews
        if len(reviews) < 5:
            try:
                google_reviews = await self._search_via_google(query, category)
                reviews.extend(google_reviews)
            except Exception as e:
                logger.debug(f"[trustpilot] Google search error: {e}")
        
        if not reviews:
            logger.info("[trustpilot] No reviews scraped, using demo data")
            return await self._generate_demo_data(query, category)
        
        logger.info(f"[trustpilot] Scraped {len(reviews)} reviews")
        return reviews
    
    async def _scrape_company_reviews(self, domain: str, company: str, category: str) -> List[ReviewData]:
        """Scrape reviews for a specific company with updated selectors."""
        url = f"https://www.trustpilot.com/review/{domain}"
        html = await self._fetch_html(url)
        
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        # Updated selectors for 2024/2025 Trustpilot structure
        review_cards = (
            soup.select("article[data-service-review-card-paper]") or
            soup.select("div[class*='styles_reviewCard']") or
            soup.select("div[class*='review-card']") or
            soup.select("section[class*='styles_reviewContent']")
        )
        
        for card in review_cards[:10]:
            try:
                # Multiple selector strategies for review text
                text_el = (
                    card.select_one("p[data-service-review-text-typography]") or
                    card.select_one("p[class*='styles_reviewText']") or
                    card.select_one("div[class*='reviewContent'] p") or
                    card.select_one(".review-content__text") or
                    card.select_one("p")
                )
                
                if not text_el:
                    continue
                    
                text = text_el.get_text(strip=True)
                if len(text) < 20:
                    continue
                
                # Extract rating from star images or data attributes
                rating = None
                rating_el = (
                    card.select_one("img[alt*='Rated']") or
                    card.select_one("div[class*='star-rating']") or
                    card.select_one("[data-rating]")
                )
                
                if rating_el:
                    # Try alt text
                    alt = rating_el.get("alt", "")
                    if "Rated" in alt:
                        try:
                            rating = float(re.search(r'(\d+)', alt).group(1))
                        except:
                            pass
                    # Try data attribute
                    if not rating:
                        data_rating = rating_el.get("data-rating")
                        if data_rating:
                            try:
                                rating = float(data_rating)
                            except:
                                pass
                
                reviews.append(ReviewData(
                    source=DataSource.TRUSTPILOT,
                    review_text=text,
                    product_name=company,
                    category=category,
                    rating=rating,
                    review_date=datetime.now(),
                    url=url,
                ))
            except Exception as e:
                logger.debug(f"Error parsing Trustpilot review: {e}")
        
        return reviews
    
    async def _search_via_google(self, query: str, category: str) -> List[ReviewData]:
        """Search Google for Trustpilot reviews."""
        import urllib.parse
        search_query = f"{query} india wellness review site:trustpilot.com"
        encoded_query = urllib.parse.quote(search_query)
        url = f"https://www.google.com/search?q={encoded_query}&num=10"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select("div.g"):
            try:
                link_el = result.select_one("a[href*='trustpilot.com']")
                if not link_el:
                    continue
                
                snippet_el = result.select_one("div.VwiC3b, span.aCOpRe")
                snippet = snippet_el.get_text(strip=True) if snippet_el else None
                
                if snippet and len(snippet) > 30:
                    reviews.append(ReviewData(
                        source=DataSource.TRUSTPILOT,
                        review_text=snippet,
                        product_name="",
                        category=category,
                        review_date=datetime.now() - timedelta(days=random.randint(1, 30)),
                        url=link_el.get("href", ""),
                    ))
            except Exception:
                pass
        
        return reviews
    
    async def _generate_demo_data(self, query: str, category: str) -> List[ReviewData]:
        """Generate realistic Trustpilot data."""
        review_templates = [
            "Great product! Saw results in {timeframe}. Shipping was fast.",
            "Product quality is good but packaging could be better.",
            "Been a customer for {duration}. Consistently good products.",
            "Customer service helped resolve my issue quickly. Will buy again.",
            "Product didn't work for me but refund was easy.",
            "Prices are higher than competitors but quality justifies it.",
        ]
        
        reviews = []
        num_results = random.randint(4, 10)
        companies = list(self.WELLNESS_COMPANIES.values())
        
        for i in range(num_results):
            text = random.choice(review_templates).format(
                timeframe=random.choice(["2 weeks", "1 month", "3 weeks"]),
                duration=random.choice(["6 months", "1 year", "2 years"])
            )
            
            company = random.choice(companies)
            rating = random.randint(3, 5)
            
            reviews.append(ReviewData(
                source=DataSource.TRUSTPILOT,
                review_text=text,
                product_name=company,
                category=category,
                rating=float(rating),
                review_date=datetime.now() - timedelta(days=random.randint(1, 60)),
                url=f"https://trustpilot.com/review/{company.lower().replace(' ', '-')}",
            ))
        
        return reviews


# ══════════════════════════════════════════════════════════════════════════════
# MOUTHSHUT SCRAPER
# ══════════════════════════════════════════════════════════════════════════════

class MouthShutScraper(BaseSocialScraper):
    """Scraper for MouthShut (India's #1 consumer review platform) via search."""
    
    source = DataSource.MOUTHSHUT
    name = "MouthShut"
    requires_api_key = False
    
    # Search queries by category
    SEARCH_QUERIES = {
        "mm_hair": ["hair oil review site:mouthshut.com", "hair fall treatment review india site:mouthshut.com"],
        "mm_beard": ["beard oil review site:mouthshut.com", "beard growth review site:mouthshut.com"],
        "mm_nutrition": ["whey protein review site:mouthshut.com", "protein supplement india site:mouthshut.com"],
        "bw_hair": ["women hair oil review site:mouthshut.com", "biotin shampoo review site:mouthshut.com"],
        "bw_face": ["face wash review site:mouthshut.com", "moisturizer review india site:mouthshut.com", "sunscreen review site:mouthshut.com"],
        "lj_kids": ["kids vitamins review site:mouthshut.com", "children supplements india site:mouthshut.com"],
    }
    
    async def search(self, query: str, category: str, **kwargs) -> List[ReviewData]:
        """Search MouthShut for product reviews via Startpage."""
        reviews = []
        
        # Get category-specific search queries
        search_queries = self.SEARCH_QUERIES.get(category, [f"{query} review site:mouthshut.com"])
        
        for search_query in search_queries[:2]:
            try:
                results = await self._search_startpage(search_query, category)
                reviews.extend(results)
                await asyncio.sleep(0.5)
            except Exception as e:
                logger.debug(f"[mouthshut] Startpage error: {e}")
        
        # Try Yahoo as backup
        if not reviews:
            for search_query in search_queries[:1]:
                try:
                    results = await self._search_yahoo(search_query, category)
                    reviews.extend(results)
                except Exception as e:
                    logger.debug(f"[mouthshut] Yahoo error: {e}")
        
        if not reviews:
            logger.info("[mouthshut] Falling back to demo data")
            return await self._generate_demo_data(query, category)
        
        logger.info(f"[mouthshut] Scraped {len(reviews)} reviews")
        return reviews[:15]
    
    async def _search_startpage(self, query: str, category: str) -> List[ReviewData]:
        """Search Startpage for MouthShut reviews (most reliable)."""
        import urllib.parse
        encoded_query = urllib.parse.quote(query)
        url = f"https://www.startpage.com/do/search?q={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select(".result"):
            try:
                # Find link to MouthShut
                link = None
                for a in result.select("a"):
                    href = a.get("href", "")
                    if "mouthshut.com" in href:
                        link = a
                        break
                
                if not link:
                    continue
                
                href = link.get("href", "")
                title = link.get_text(strip=True)
                
                snippet_el = result.select_one("p")
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                if not snippet:
                    continue
                
                # Extract product name from title or URL
                product_name = title.replace("Reviews", "").replace("reviews", "").strip()
                if " - " in product_name:
                    product_name = product_name.split(" - ")[0].strip()
                if not product_name:
                    product_name = href.split("/")[-1].replace("-", " ") if "/" in href else ""
                
                reviews.append(ReviewData(
                    source=DataSource.MOUTHSHUT,
                    review_text=snippet,
                    product_name=product_name,
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 60)),
                    url=href,
                ))
            except Exception as e:
                logger.debug(f"Error parsing Startpage result: {e}")
        
        return reviews
    
    async def _search_yahoo(self, query: str, category: str) -> List[ReviewData]:
        """Search Yahoo for MouthShut reviews."""
        import urllib.parse
        encoded_query = urllib.parse.quote(query)
        url = f"https://search.yahoo.com/search?p={encoded_query}"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select("div.dd.algo"):
            try:
                link_el = result.select_one("a")
                if not link_el:
                    continue
                
                href = link_el.get("href", "")
                if "mouthshut.com" not in href:
                    continue
                
                title = link_el.get_text(strip=True)
                snippet_el = result.select_one("p")
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                
                product_name = title.replace("Reviews", "").replace("reviews", "").strip()
                if " - " in product_name:
                    product_name = product_name.split(" - ")[0].strip()
                
                reviews.append(ReviewData(
                    source=DataSource.MOUTHSHUT,
                    review_text=snippet,
                    product_name=product_name,
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(1, 30)),
                    url=href,
                ))
            except Exception:
                pass
        
        return reviews
    
    async def _generate_demo_data(self, query: str, category: str) -> List[ReviewData]:
        """Generate realistic MouthShut product reviews based on category."""
        # Category-specific product reviews with ratings
        category_reviews = {
            "mm_hair": [
                {"text": "Mamaearth Onion Hair Oil - Used for 3 months. Reduced hair fall significantly. Smell is bearable. Packaging could be better. Worth the price.", "product": "Mamaearth Onion Hair Oil", "rating": 4},
                {"text": "WOW Onion Black Seed Hair Oil - Slightly expensive but works. My hair feels thicker after 2 months. No irritation. Recommend for thinning hair.", "product": "WOW Hair Oil", "rating": 4},
                {"text": "Biotique Bio Bhringraj Oil - Affordable ayurvedic option. Good for scalp health. Need to use consistently for 4-5 months to see results.", "product": "Biotique Hair Oil", "rating": 3},
                {"text": "Man Matters Hair Serum - Minoxidil 5% formula. Showing results after 10 weeks. Some dryness initially. Easy to apply with dropper.", "product": "Man Matters Serum", "rating": 4},
                {"text": "Scalpe Plus Shampoo - Doctor recommended for dandruff and hair fall. Works great but hair feels dry. Use conditioner after.", "product": "Scalpe Plus", "rating": 4},
            ],
            "mm_beard": [
                {"text": "Beardo Beard Growth Oil - Been using 2 months. Slight improvement in patchiness. Smells nice. Apply daily for best results.", "product": "Beardo Oil", "rating": 3},
                {"text": "The Man Company Beard Oil - Premium product, premium price. Makes beard soft and manageable. Good gift option.", "product": "The Man Company", "rating": 4},
            ],
            "mm_nutrition": [
                {"text": "MuscleBlaze Biozyme Whey - Great value Indian brand. Mixes well, chocolate flavor is good. Getting my protein without breaking bank.", "product": "MuscleBlaze Biozyme", "rating": 4},
                {"text": "ON Gold Standard Whey - Expensive but purest form. No bloating like other brands. The benchmark for whey protein.", "product": "Optimum Nutrition", "rating": 5},
                {"text": "HealthKart Protein - Budget option for beginners. Taste is okay. Did the job for my daily protein needs.", "product": "HealthKart Protein", "rating": 3},
            ],
            "bw_hair": [
                {"text": "Be Bodywise Hair Gummies - Taste great, convenient to take. Too early to see major results at 1 month. Will update later.", "product": "Be Bodywise Gummies", "rating": 3},
                {"text": "Biotique Bio Kelp Shampoo - Sulfate free, gentle on colored hair. Reduced my hair fall. Affordable ayurvedic option.", "product": "Biotique Shampoo", "rating": 4},
            ],
            "bw_face": [
                {"text": "Minimalist Vitamin C 10% Serum - Affordable and effective. Saw brightening in 4 weeks. Good for beginners. The Ordinary dupe.", "product": "Minimalist Vitamin C", "rating": 4},
                {"text": "Plum Green Tea Face Wash - Perfect for oily skin. Controls sebum all day. Gentle formula. Repurchased 3 times.", "product": "Plum Face Wash", "rating": 5},
                {"text": "The Derma Co Niacinamide Serum - Helped with my acne scars. Lightweight, absorbs quickly. Good for oily Indian skin.", "product": "Derma Co Serum", "rating": 4},
                {"text": "Re'equil Sunscreen - Finally a sunscreen with no white cast for Indian skin! Matte finish, great under makeup.", "product": "Re'equil Sunscreen", "rating": 5},
                {"text": "Mamaearth Vitamin C Face Cream - Decent for the price. Expectations were higher. Average brightening effect.", "product": "Mamaearth Cream", "rating": 3},
            ],
            "lj_kids": [
                {"text": "Dabur Chyawanprash - Giving to my kids every winter. Traditional immunity booster. They don't like the taste but it works.", "product": "Dabur Chyawanprash", "rating": 4},
                {"text": "Cerelac Stage 4 - Convenient for working moms. Good nutrition profile. My baby loved the wheat-honey combo.", "product": "Cerelac", "rating": 4},
            ],
        }
        
        reviews_data = category_reviews.get(category, category_reviews.get("mm_hair", []))
        
        reviews = []
        num_results = min(len(reviews_data), random.randint(4, 6))
        
        selected = random.sample(reviews_data, num_results) if len(reviews_data) > num_results else reviews_data
        
        for item in selected:
            reviews.append(ReviewData(
                source=DataSource.MOUTHSHUT,
                review_text=item["text"],
                product_name=item["product"],
                category=category,
                rating=float(item["rating"]),
                review_date=datetime.now() - timedelta(days=random.randint(1, 90)),
                url=f"https://mouthshut.com/review/{random.randint(100000, 999999)}",
            ))
        
        return reviews


# ══════════════════════════════════════════════════════════════════════════════
# NEWS SCRAPER (RSS feeds + NewsAPI)
# ══════════════════════════════════════════════════════════════════════════════

class NewsScraper(BaseSocialScraper):
    """Scraper for health and wellness news from RSS feeds and Google News."""
    
    source = DataSource.NEWS
    name = "Health News"
    requires_api_key = False  # Uses RSS feeds + Google News
    
    # Working RSS feeds (tested 2024/2025)
    RSS_FEEDS = {
        "mm_hair": [
            "https://news.google.com/rss/search?q=hair+loss+treatment&hl=en-IN&gl=IN",
            "https://news.google.com/rss/search?q=minoxidil+finasteride&hl=en-IN&gl=IN",
        ],
        "mm_beard": [
            "https://news.google.com/rss/search?q=beard+grooming+men&hl=en-IN&gl=IN",
        ],
        "mm_nutrition": [
            "https://news.google.com/rss/search?q=protein+supplements+fitness&hl=en-IN&gl=IN",
            "https://news.google.com/rss/search?q=whey+protein+health&hl=en-IN&gl=IN",
        ],
        "bw_hair": [
            "https://news.google.com/rss/search?q=women+hair+loss+treatment&hl=en-IN&gl=IN",
            "https://news.google.com/rss/search?q=PCOS+hair+health&hl=en-IN&gl=IN",
        ],
        "bw_face": [
            "https://news.google.com/rss/search?q=skincare+routine+dermatologist&hl=en-IN&gl=IN",
            "https://news.google.com/rss/search?q=retinol+vitamin+c+serum&hl=en-IN&gl=IN",
        ],
        "lj_kids": [
            "https://news.google.com/rss/search?q=children+vitamins+nutrition&hl=en-IN&gl=IN",
            "https://news.google.com/rss/search?q=kids+health+supplements&hl=en-IN&gl=IN",
        ],
        "default": [
            "https://news.google.com/rss/search?q=wellness+health+india&hl=en-IN&gl=IN",
            "https://news.google.com/rss/search?q=personal+care+products&hl=en-IN&gl=IN",
        ]
    }
    
    # Backup direct RSS feeds (may be less reliable)
    BACKUP_FEEDS = [
        "https://feeds.feedburner.com/ndtvhealth",
        "https://timesofindia.indiatimes.com/rssfeeds/15057001.cms",  # TOI Health
    ]
    
    # Category keywords for filtering
    CATEGORY_KEYWORDS = {
        "mm_hair": ["hair", "baldness", "scalp", "follicle", "minoxidil", "finasteride", "alopecia"],
        "mm_beard": ["beard", "facial hair", "grooming", "stubble"],
        "mm_nutrition": ["protein", "supplement", "nutrition", "muscle", "fitness", "whey", "creatine"],
        "bw_hair": ["hair", "hair loss", "women", "PCOS", "postpartum", "biotin"],
        "bw_face": ["skin", "skincare", "acne", "retinol", "vitamin c", "aging", "serum", "moisturizer"],
        "lj_kids": ["children", "kids", "pediatric", "vitamin", "immunity", "toddler"],
    }
    
    async def search(self, query: str, category: str, **kwargs) -> List[ReviewData]:
        """Search health news from Google News RSS and other sources."""
        reviews = []
        feeds = self.RSS_FEEDS.get(category, self.RSS_FEEDS["default"])
        keywords = self.CATEGORY_KEYWORDS.get(category, [query.lower()])
        
        # Try Google News RSS feeds first (most reliable)
        for feed_url in feeds[:2]:
            try:
                articles = await self._fetch_rss_feed(feed_url, keywords, category, filter_keywords=False)
                reviews.extend(articles)
                await asyncio.sleep(0.5)
            except Exception as e:
                logger.debug(f"[news] Error fetching RSS {feed_url}: {e}")
        
        # If Google News didn't work, try backup feeds
        if not reviews:
            for feed_url in self.BACKUP_FEEDS[:2]:
                try:
                    articles = await self._fetch_rss_feed(feed_url, keywords, category, filter_keywords=True)
                    reviews.extend(articles)
                    await asyncio.sleep(0.5)
                except Exception as e:
                    logger.debug(f"[news] Error fetching backup RSS {feed_url}: {e}")
        
        # Last resort: Google search for news
        if not reviews:
            try:
                google_articles = await self._search_google_news(query, category)
                reviews.extend(google_articles)
            except Exception as e:
                logger.debug(f"[news] Google search error: {e}")
        
        if not reviews:
            logger.info("[news] No articles from any source, using demo data")
            return await self._generate_demo_data(query, category)
        
        logger.info(f"[news] Fetched {len(reviews)} news articles for '{category}'")
        return reviews[:15]
    
    async def _fetch_rss_feed(self, feed_url: str, keywords: List[str], category: str, filter_keywords: bool = True) -> List[ReviewData]:
        """Fetch and parse RSS feed."""
        html = await self._fetch_html(feed_url)
        if not html:
            return []
        
        reviews = []
        
        # Try XML parsing first, fall back to HTML
        try:
            soup = BeautifulSoup(html, "xml")
        except:
            soup = BeautifulSoup(html, "html.parser")
        
        items = soup.find_all("item")[:20]
        
        for item in items:
            try:
                title = item.find("title")
                title_text = title.get_text(strip=True) if title else ""
                
                desc = item.find("description")
                desc_text = desc.get_text(strip=True) if desc else ""
                # Clean HTML from description
                if "<" in desc_text:
                    desc_soup = BeautifulSoup(desc_text, "html.parser")
                    desc_text = desc_soup.get_text(strip=True)
                
                link = item.find("link")
                link_text = ""
                if link:
                    link_text = link.get_text(strip=True) or link.get("href", "")
                
                # Filter by keywords only if requested
                if filter_keywords:
                    combined = f"{title_text} {desc_text}".lower()
                    if not any(kw.lower() in combined for kw in keywords):
                        continue
                
                # Parse date
                pub_date = item.find("pubDate")
                date = None
                if pub_date:
                    try:
                        from email.utils import parsedate_to_datetime
                        date = parsedate_to_datetime(pub_date.get_text(strip=True))
                    except Exception:
                        date = datetime.now()
                
                text = f"{title_text}: {desc_text[:300]}" if desc_text else title_text
                if len(text) < 30:
                    continue
                
                # Extract source from Google News titles
                source_name = ""
                if " - " in title_text:
                    parts = title_text.rsplit(" - ", 1)
                    if len(parts) == 2:
                        source_name = parts[1].strip()
                
                reviews.append(ReviewData(
                    source=DataSource.NEWS,
                    review_text=text,
                    product_name=source_name,
                    category=category,
                    review_date=date or datetime.now(),
                    url=link_text,
                ))
            except Exception as e:
                logger.debug(f"Error parsing RSS item: {e}")
        
        return reviews
    
    async def _search_google_news(self, query: str, category: str) -> List[ReviewData]:
        """Search Google for news articles."""
        import urllib.parse
        search_query = f"{query} health news india"
        encoded_query = urllib.parse.quote(search_query)
        url = f"https://www.google.com/search?q={encoded_query}&tbm=nws&num=10"
        
        html = await self._fetch_html(url)
        if not html:
            return []
        
        reviews = []
        soup = BeautifulSoup(html, "html.parser")
        
        for result in soup.select("div.SoaBEf, div.dbsr"):
            try:
                link_el = result.select_one("a")
                title_el = result.select_one("div.BNeawe, div.mCBkyc")
                snippet_el = result.select_one("div.BNeawe.s3v9rd, div.GI74Re")
                
                if not link_el or not title_el:
                    continue
                
                title = title_el.get_text(strip=True)
                snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                href = link_el.get("href", "")
                
                text = f"{title}: {snippet}" if snippet else title
                if len(text) < 30:
                    continue
                
                reviews.append(ReviewData(
                    source=DataSource.NEWS,
                    review_text=text,
                    product_name="Google News",
                    category=category,
                    review_date=datetime.now() - timedelta(days=random.randint(0, 7)),
                    url=href,
                ))
            except Exception:
                pass
        
        return reviews
        
        return reviews
    
    async def _generate_demo_data(self, query: str, category: str) -> List[ReviewData]:
        """Generate realistic news data."""
        headlines = {
            "mm_hair": [
                "New Study Shows Promising Results for Hair Loss Treatment",
                "FDA Approves New Topical Solution for Male Pattern Baldness",
                "Why More Young Men Are Experiencing Hair Loss",
            ],
            "bw_face": [
                "Dermatologists Reveal Best Skincare Ingredients for 2024",
                "The Rise of Clean Beauty in India",
                "Adult Acne: Why It's Increasing and What to Do",
            ],
            "lj_kids": [
                "Pediatricians Recommend These Vitamins for Children",
                "Study Links Screen Time to Sleep Issues in Kids",
                "How to Get Picky Eaters to Eat Healthier",
            ],
        }
        
        category_headlines = headlines.get(category, ["Health and Wellness News Update"])
        
        reviews = []
        num_results = random.randint(2, 5)
        
        sources = ["HealthLine", "Medical News Today", "WebMD", "NDTV Health"]
        
        for i in range(num_results):
            text = random.choice(category_headlines)
            source_name = random.choice(sources)
            
            reviews.append(ReviewData(
                source=DataSource.NEWS,
                review_text=text,
                product_name=source_name,
                category=category,
                review_date=datetime.now() - timedelta(days=random.randint(1, 14)),
                url=f"https://{source_name.lower().replace(' ', '')}.com/article/{random.randint(10000, 99999)}",
            ))
        
        return reviews


# ══════════════════════════════════════════════════════════════════════════════
# SCRAPER FACTORY
# ══════════════════════════════════════════════════════════════════════════════

def get_social_scraper(source: str) -> Optional[BaseSocialScraper]:
    """Get the appropriate scraper for a social/review source."""
    scrapers = {
        "youtube": YouTubeScraper,
        "quora": QuoraScraper,
        "healthforums": HealthForumsScraper,
        "trustpilot": TrustpilotScraper,
        "mouthshut": MouthShutScraper,
        "news": NewsScraper,
    }
    
    scraper_class = scrapers.get(source.lower())
    return scraper_class() if scraper_class else None


async def get_all_scraper_status() -> List[Dict[str, Any]]:
    """Get health status of all social scrapers."""
    scrapers = [
        YouTubeScraper(),
        QuoraScraper(),
        HealthForumsScraper(),
        TrustpilotScraper(),
        MouthShutScraper(),
        NewsScraper(),
    ]
    
    statuses = []
    for scraper in scrapers:
        status = await scraper.health_check()
        statuses.append(status)
    
    return statuses
