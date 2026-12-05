"""
Project Prism — Reddit Scraper (JSON Endpoints)

Scrapes relevant subreddits using Reddit's public JSON endpoints (no API key required).
"""

import asyncio
import logging
import random
from datetime import datetime
from typing import List, Optional
from urllib.parse import quote_plus

import aiohttp

from models import DataSource, RedditPost, ReviewData
from config.settings import settings

logger = logging.getLogger("Project Prism.scrapers.reddit")

# Rate limiting settings
REQUESTS_PER_MINUTE = 30  # Conservative limit to avoid being blocked
REQUEST_DELAY_MIN = 2.0   # Minimum seconds between requests
REQUEST_DELAY_MAX = 4.0   # Maximum seconds between requests

# User agents rotation to avoid being blocked
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
]

# Subreddit + query mapping per category (Mosaic Wellness Brands)
# Brands: Man Matters, Be Bodywise, Little Joys, Root Labs
SUBREDDIT_MAP = {
    # ═══════════════════════════════════════════════════════════════
    # MAN MATTERS CATEGORIES (Men's Wellness)
    # ═══════════════════════════════════════════════════════════════
    "mm_hair": {
        "subreddits": [
            "tressless",
            "HaircareScience",
            "malegrooming",
            "IndianSkincareAddicts",
        ],
        "queries": [
            "men hair loss India",
            "male pattern baldness treatment",
            "minoxidil results men",
            "finasteride India",
            "hair regrowth kit men",
            "hair fall solution men",
            "biotin hair men",
        ],
    },
    "mm_beard": {
        "subreddits": [
            "Minoxbeards",
            "beards",
            "malegrooming",
        ],
        "queries": [
            "beard growth India",
            "minoxidil beard",
            "patchy beard solution",
            "beard growth serum",
            "uneven beard treatment",
        ],
    },
    "mm_nutrition": {
        "subreddits": [
            "IndiaFitness",
            "Supplements",
            "fitness",
            "nutrition",
        ],
        "queries": [
            "creatine India",
            "protein powder men India",
            "shilajit benefits",
            "ashwagandha men",
            "superblend protein",
            "gym supplements India",
        ],
    },
    "mm_performance": {
        "subreddits": [
            "Supplements",
            "IndiaFitness",
            "malegrooming",
        ],
        "queries": [
            "testosterone booster India",
            "stamina supplements men",
            "performance supplements",
            "vitality supplements India",
            "shilajit performance",
            "sexual wellness men",
        ],
    },
    "mm_skin": {
        "subreddits": [
            "IndianSkincareAddicts",
            "SkincareAddiction",
            "malegrooming",
        ],
        "queries": [
            "men skincare routine India",
            "anti aging men",
            "pigmentation treatment men",
            "men face wash",
            "dark circles men",
        ],
    },
    "mm_hygiene": {
        "subreddits": [
            "malegrooming",
            "IndianSkincareAddicts",
        ],
        "queries": [
            "body odour solution men",
            "men hygiene products India",
            "intimate hygiene men",
        ],
    },
    # ═══════════════════════════════════════════════════════════════
    # BE BODYWISE CATEGORIES (Women's Wellness)
    # ═══════════════════════════════════════════════════════════════
    "bw_hair": {
        "subreddits": [
            "IndianSkincareAddicts",
            "HaircareScience",
            "femalehairloss",
            "longhair",
        ],
        "queries": [
            "women hair loss India",
            "biotin hair gummies",
            "hair growth serum women",
            "keratin shampoo",
            "anti dandruff serum",
            "postpartum hair fall",
            "PCOS hair loss",
        ],
    },
    "bw_body": {
        "subreddits": [
            "IndianSkincareAddicts",
            "SkincareAddiction",
        ],
        "queries": [
            "body acne treatment India",
            "niacinamide body wash",
            "dry skin body care",
            "keratosis pilaris India",
            "body care routine women",
        ],
    },
    "bw_face": {
        "subreddits": [
            "IndianSkincareAddicts",
            "SkincareAddiction",
            "AsianBeauty",
            "30PlusSkinCare",
        ],
        "queries": [
            "vitamin c serum India",
            "retinol India",
            "pigmentation treatment women",
            "anti aging serum India",
            "niacinamide serum",
            "hyaluronic acid India",
        ],
    },
    "bw_sun": {
        "subreddits": [
            "IndianSkincareAddicts",
            "SkincareAddiction",
        ],
        "queries": [
            "sunscreen SPF 50 India",
            "best sunscreen India",
            "UV protection skincare",
            "sunscreen oily skin India",
        ],
    },
    "bw_health": {
        "subreddits": [
            "Supplements",
            "PCOS",
            "TwoXIndia",
            "xxfitness",
        ],
        "queries": [
            "magnesium gummies women",
            "sleep supplements women",
            "stress relief supplements women",
            "women multivitamin India",
            "iron supplements women",
        ],
    },
    # ═══════════════════════════════════════════════════════════════
    # LITTLE JOYS CATEGORIES (Kids' Health)
    # ═══════════════════════════════════════════════════════════════
    "lj_kids": {
        "subreddits": [
            "IndianParents",
            "Parenting",
            "Mommit",
            "beyondthebump",
        ],
        "queries": [
            "kids vitamins India",
            "children supplements India",
            "kids gummies vitamins",
            "toddler nutrition India",
            "kids immunity booster",
            "children multivitamin gummies",
        ],
    },
    # ═══════════════════════════════════════════════════════════════
    # ROOT LABS CATEGORIES (Unisex Ayurvedic - USA Market)
    # ═══════════════════════════════════════════════════════════════
    "rl_ayurveda": {
        "subreddits": [
            "Supplements",
            "Nootropics",
            "Ayurveda",
        ],
        "queries": [
            "shilajit gummies",
            "ashwagandha gummies",
            "sea moss gummies",
            "turmeric gummies",
            "ayurvedic supplements USA",
        ],
    },
    "rl_energy": {
        "subreddits": [
            "Supplements",
            "Nootropics",
            "fitness",
        ],
        "queries": [
            "natural energy supplements",
            "shilajit energy",
            "ashwagandha benefits",
            "adaptogen supplements",
        ],
    },
    # ═══════════════════════════════════════════════════════════════
    # GENERAL / CROSS-BRAND CATEGORIES
    # ═══════════════════════════════════════════════════════════════
    "mens_haircare": {
        "subreddits": [
            "IndianSkincareAddicts",
            "tressless",
            "HaircareScience",
            "malegrooming",
            "Minoxbeards",
        ],
        "queries": [
            "men hair loss India",
            "male pattern baldness treatment",
            "minoxidil results men",
            "finasteride India",
            "hair transplant India",
            "men hair fall solution",
            "biotin hair growth men",
            "DHT blocker India",
        ],
    },
    "womens_haircare": {
        "subreddits": [
            "IndianSkincareAddicts",
            "HaircareScience",
            "femalehairloss",
            "longhair",
            "curlyhair",
        ],
        "queries": [
            "women hair loss India",
            "female hair thinning treatment",
            "postpartum hair loss",
            "PCOS hair fall",
            "hair growth serum women",
            "keratin treatment India",
            "hair oil for women India",
            "biotin supplements women",
        ],
    },
    "hair_loss": {
        "subreddits": [
            "IndianSkincareAddicts",
            "tressless",
            "HaircareScience",
            "femalehairloss",
        ],
        "queries": [
            "hair fall solution India",
            "hair loss treatment",
            "minoxidil",
            "hair regrowth",
            "scalp treatment India",
            "hair thinning remedy",
        ],
    },
    "mens_skincare": {
        "subreddits": [
            "IndianSkincareAddicts",
            "SkincareAddiction",
            "malegrooming",
        ],
        "queries": [
            "men skincare routine India",
            "men face wash India",
            "men moisturizer India",
            "men sunscreen India",
            "beard care India",
            "anti aging men India",
            "men acne treatment",
            "men dark circles treatment",
        ],
    },
    "womens_skincare": {
        "subreddits": [
            "IndianSkincareAddicts",
            "SkincareAddiction",
            "AsianBeauty",
            "30PlusSkinCare",
        ],
        "queries": [
            "women skincare routine India",
            "anti aging serum India",
            "vitamin c serum India",
            "retinol India",
            "pigmentation treatment India",
            "women sunscreen India",
            "night cream India",
            "hyaluronic acid India",
        ],
    },
    "acne": {
        "subreddits": [
            "IndianSkincareAddicts",
            "SkincareAddiction",
            "acne",
        ],
        "queries": [
            "acne treatment India",
            "pimple skincare routine",
            "salicylic acid India",
            "acne scars treatment",
            "hormonal acne India",
            "niacinamide acne",
        ],
    },
    "skincare": {
        "subreddits": [
            "IndianSkincareAddicts",
            "SkincareAddiction",
            "AsianBeauty",
        ],
        "queries": [
            "skincare routine India",
            "moisturizer India",
            "sunscreen India",
            "vitamin c serum",
            "best skincare brands India",
        ],
    },
    "mens_supplements": {
        "subreddits": [
            "IndianSkincareAddicts",
            "Supplements",
            "nutrition",
            "fitness",
            "IndiaFitness",
        ],
        "queries": [
            "men supplements India",
            "testosterone booster India",
            "ashwagandha men India",
            "zinc supplements India",
            "multivitamin men India",
            "protein powder India",
            "gym supplements India",
            "men sexual health supplements",
        ],
    },
    "womens_supplements": {
        "subreddits": [
            "IndianSkincareAddicts",
            "Supplements",
            "PCOS",
            "TwoXIndia",
            "xxfitness",
        ],
        "queries": [
            "women supplements India",
            "iron supplements women India",
            "biotin supplements India",
            "collagen supplements India",
            "PCOS supplements India",
            "prenatal vitamins India",
            "calcium supplements women",
            "women multivitamin India",
        ],
    },
    "supplements": {
        "subreddits": [
            "Supplements",
            "nutrition",
            "IndianSkincareAddicts",
            "Nootropics",
        ],
        "queries": [
            "supplements India",
            "vitamins India",
            "ashwagandha benefits",
            "omega 3 India",
            "vitamin D India",
            "probiotics India",
            "ayurvedic supplements India",
        ],
    },
    "wellness": {
        "subreddits": [
            "IndianSkincareAddicts",
            "Supplements",
            "wellness",
            "Ayurveda",
        ],
        "queries": [
            "wellness routine India",
            "immunity booster India",
            "sleep supplements India",
            "stress relief supplements",
            "gut health India",
            "ayurvedic wellness",
        ],
    },
    "weight_management": {
        "subreddits": [
            "IndiaFitness",
            "loseit",
            "Supplements",
            "nutrition",
        ],
        "queries": [
            "weight loss supplements India",
            "fat burner India",
            "metabolism booster India",
            "appetite suppressant natural",
            "weight management India",
        ],
    },
    "sleep_stress": {
        "subreddits": [
            "Supplements",
            "sleep",
            "Nootropics",
        ],
        "queries": [
            "sleep supplements India",
            "melatonin India",
            "ashwagandha sleep",
            "stress relief supplements India",
            "anxiety supplements natural",
        ],
    },
    "sexual_wellness": {
        "subreddits": [
            "Supplements",
            "IndianSkincareAddicts",
        ],
        "queries": [
            "sexual wellness supplements India",
            "libido supplements natural",
            "performance supplements men",
            "hormonal balance supplements",
        ],
    },
}


class RedditJSONScraper:
    """Scrapes Reddit using public JSON endpoints (no API key required)."""

    source = DataSource.REDDIT
    # Use old.reddit.com which is more permissive with JSON endpoints
    BASE_URL = "https://old.reddit.com"

    def __init__(self):
        self._session: Optional[aiohttp.ClientSession] = None
        self._last_request_time: float = 0

    def _get_headers(self) -> dict:
        """Get randomized headers to better mimic a browser."""
        ua = random.choice(USER_AGENTS)
        return {
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
        }

    async def _rate_limit(self):
        """Implement rate limiting between requests."""
        current_time = asyncio.get_event_loop().time()
        time_since_last = current_time - self._last_request_time
        delay = random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)
        
        if time_since_last < delay:
            await asyncio.sleep(delay - time_since_last)
        
        self._last_request_time = asyncio.get_event_loop().time()

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    async def _fetch_json(self, url: str, retries: int = 3) -> Optional[dict]:
        """Fetch JSON from a Reddit URL with retry logic."""
        session = await self._get_session()
        
        for attempt in range(retries):
            try:
                await self._rate_limit()
                
                target_url = url
                if settings.scraping.api_key:
                    from urllib.parse import quote
                    encoded_url = quote(url)
                    target_url = f"http://api.scraperapi.com?api_key={settings.scraping.api_key}&url={encoded_url}"
                
                async with session.get(target_url, headers=self._get_headers()) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status == 429:
                        # Rate limited - wait longer
                        wait_time = (attempt + 1) * 10
                        logger.warning(f"Rate limited, waiting {wait_time}s before retry")
                        await asyncio.sleep(wait_time)
                    elif response.status == 403:
                        logger.warning(f"Access forbidden for {url}")
                        return None
                    else:
                        logger.warning(f"HTTP {response.status} for {url}")
                        
            except asyncio.TimeoutError:
                logger.warning(f"Timeout fetching {url}, attempt {attempt + 1}/{retries}")
            except aiohttp.ClientError as e:
                logger.error(f"Client error fetching {url}: {e}")
            except Exception as e:
                logger.error(f"Unexpected error fetching {url}: {e}")
            
            if attempt < retries - 1:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        return None

    async def _fetch_subreddit_posts(
        self, subreddit: str, sort: str = "hot", limit: int = 25
    ) -> List[dict]:
        """Fetch posts from a subreddit."""
        url = f"{self.BASE_URL}/r/{subreddit}/{sort}.json?limit={limit}"
        data = await self._fetch_json(url)
        
        if data and "data" in data and "children" in data["data"]:
            return [child["data"] for child in data["data"]["children"]]
        return []

    async def _search_subreddit(
        self, subreddit: str, query: str, sort: str = "relevance", 
        time_filter: str = "year", limit: int = 25
    ) -> List[dict]:
        """Search within a subreddit."""
        encoded_query = quote_plus(query)
        url = (
            f"{self.BASE_URL}/r/{subreddit}/search.json"
            f"?q={encoded_query}&restrict_sr=on&sort={sort}&t={time_filter}&limit={limit}"
        )
        data = await self._fetch_json(url)
        
        if data and "data" in data and "children" in data["data"]:
            return [child["data"] for child in data["data"]["children"]]
        return []

    async def _fetch_post_comments(
        self, permalink: str, limit: int = 10
    ) -> List[dict]:
        """Fetch comments for a specific post."""
        url = f"{self.BASE_URL}{permalink}.json?limit={limit}"
        data = await self._fetch_json(url)
        
        comments = []
        if data and len(data) > 1 and "data" in data[1]:
            for child in data[1]["data"].get("children", []):
                if child.get("kind") == "t1":  # t1 = comment
                    comments.append(child["data"])
        return comments

    def _parse_post(self, post_data: dict, subreddit: str) -> RedditPost:
        """Parse raw post data into RedditPost model."""
        created_utc = post_data.get("created_utc", 0)
        return RedditPost(
            subreddit=subreddit,
            title=post_data.get("title", ""),
            body=post_data.get("selftext", ""),
            score=post_data.get("score", 0),
            num_comments=post_data.get("num_comments", 0),
            author=post_data.get("author", "[deleted]"),
            created_at=datetime.fromtimestamp(created_utc) if created_utc else None,
            url=f"https://reddit.com{post_data.get('permalink', '')}",
            is_comment=False,
        )

    def _parse_comment(
        self, comment_data: dict, post_title: str, subreddit: str
    ) -> RedditPost:
        """Parse raw comment data into RedditPost model."""
        created_utc = comment_data.get("created_utc", 0)
        return RedditPost(
            subreddit=subreddit,
            title=post_title,
            body=comment_data.get("body", ""),
            score=comment_data.get("score", 0),
            author=comment_data.get("author", "[deleted]"),
            created_at=datetime.fromtimestamp(created_utc) if created_utc else None,
            url=f"https://reddit.com{comment_data.get('permalink', '')}",
            is_comment=True,
        )

    async def scrape_posts(
        self, category: str, max_posts: int = 50, include_comments: bool = True
    ) -> List[RedditPost]:
        """Scrape Reddit posts and comments for a category."""
        config = SUBREDDIT_MAP.get(category, {})
        subreddits = config.get("subreddits", [])
        queries = config.get("queries", [category])
        
        if not subreddits:
            # Default: search across general subreddits
            subreddits = ["all"]
            queries = [category]
        
        posts: List[RedditPost] = []
        seen_urls = set()  # Deduplicate posts

        for sub_name in subreddits:
            try:
                for query in queries:
                    # Search within subreddit
                    raw_posts = await self._search_subreddit(
                        sub_name, query, limit=min(max_posts, 25)
                    )
                    
                    for raw_post in raw_posts:
                        post = self._parse_post(raw_post, sub_name)
                        
                        # Skip duplicates
                        if post.url in seen_urls:
                            continue
                        seen_urls.add(post.url)
                        
                        # Skip removed/deleted posts
                        if post.body in ["[removed]", "[deleted]", ""]:
                            if not post.title:
                                continue
                        
                        posts.append(post)
                        
                        # Fetch top comments if enabled
                        if include_comments and raw_post.get("num_comments", 0) > 0:
                            permalink = raw_post.get("permalink", "")
                            if permalink:
                                comments = await self._fetch_post_comments(
                                    permalink, limit=5
                                )
                                for comment_data in comments:
                                    body = comment_data.get("body", "")
                                    # Skip short or deleted comments
                                    if len(body) > 20 and body not in ["[removed]", "[deleted]"]:
                                        comment = self._parse_comment(
                                            comment_data, post.title, sub_name
                                        )
                                        posts.append(comment)
                    
                    logger.info(
                        f"Reddit: searched r/{sub_name} for '{query}', "
                        f"found {len(raw_posts)} posts"
                    )
                    
            except Exception as e:
                logger.error(f"Error scraping r/{sub_name}: {e}")

        logger.info(f"Reddit: total {len(posts)} posts/comments for category '{category}'")
        return posts

    async def scrape_hot_posts(
        self, subreddits: List[str], limit: int = 25
    ) -> List[RedditPost]:
        """Scrape hot posts from specified subreddits (no search query)."""
        posts: List[RedditPost] = []
        
        for sub_name in subreddits:
            try:
                raw_posts = await self._fetch_subreddit_posts(sub_name, "hot", limit)
                for raw_post in raw_posts:
                    post = self._parse_post(raw_post, sub_name)
                    if post.body not in ["[removed]", "[deleted]"]:
                        posts.append(post)
                        
                logger.info(f"Reddit: fetched {len(raw_posts)} hot posts from r/{sub_name}")
            except Exception as e:
                logger.error(f"Error fetching hot posts from r/{sub_name}: {e}")
        
        return posts

    def posts_to_reviews(
        self, posts: List[RedditPost], category: str
    ) -> List[ReviewData]:
        """Convert Reddit posts into ReviewData format for the pipeline."""
        reviews = []
        for post in posts:
            text = f"{post.title}\n{post.body}" if not post.is_comment else post.body
            text = text.strip()
            
            # Skip empty reviews
            if not text or len(text) < 10:
                continue
                
            reviews.append(
                ReviewData(
                    source=DataSource.REDDIT,
                    product_name="",
                    category=category,
                    review_text=text,
                    url=post.url,
                )
            )
        return reviews

    async def close(self):
        """Close the aiohttp session."""
        if self._session and not self._session.closed:
            await self._session.close()

    async def run(
        self, category: str, max_posts: int = 50, include_comments: bool = True
    ) -> List[ReviewData]:
        """Public entry point — scrape and convert Reddit data."""
        logger.info(f"[reddit] Scraping category='{category}' using JSON endpoints")
        try:
            posts = await self.scrape_posts(category, max_posts, include_comments)
            reviews = self.posts_to_reviews(posts, category)
            logger.info(f"[reddit] Got {len(reviews)} review-formatted posts")
            return reviews
        finally:
            await self.close()

    async def scrape(
        self, category: str, max_results: int = 50
    ) -> List[ReviewData]:
        """Alias for run() - used by OpportunityRadar."""
        return await self.run(category, max_posts=max_results, include_comments=True)

    async def search_subreddits(
        self, query: str, limit: int = 20
    ) -> List[dict]:
        """
        Search Reddit across multiple relevant subreddits for a query.
        Returns raw post dicts for signal detection.
        """
        logger.info(f"[reddit] Searching for '{query}' across subreddits")
        
        # Relevant health/beauty subreddits to search
        search_subs = [
            "SkincareAddiction", "HaircareScience", "IndianSkincareAddicts",
            "Haircare", "Supplements", "Fitness", "nutrition",
            "AyurvedaProducts", "IndianBeautyDeals",
        ]
        
        all_posts = []
        
        for sub in search_subs[:5]:  # Limit to 5 subreddits to avoid rate limiting
            try:
                posts = await self._search_subreddit(
                    sub, query, sort="relevance", time_filter="year", 
                    limit=min(limit, 10)
                )
                for post in posts:
                    # Add subreddit info
                    post["subreddit_name"] = sub
                    all_posts.append(post)
                    
            except Exception as e:
                logger.error(f"Error searching r/{sub}: {e}")
                continue
        
        logger.info(f"[reddit] Found {len(all_posts)} posts for query '{query}'")
        return all_posts


# Backwards compatibility alias
RedditScraper = RedditJSONScraper
