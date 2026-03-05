"""
Project Prism — Google Trends Scraper

Fetches trend data for category keywords using pytrends.
"""

import logging
import time
import random
from typing import Dict, List

from models import TrendData

logger = logging.getLogger("Project Prism.scrapers.google_trends")

# Category keyword mapping for Mosaic Wellness
TREND_KEYWORDS = {
    # Man Matters
    "mm_hair": [
        "hair fall solution men",
        "hair growth serum",
        "minoxidil India",
        "biotin for hair",
        "hair loss treatment",
    ],
    "mm_beard": [
        "beard growth oil",
        "patchy beard solution",
        "minoxidil beard",
        "beard growth serum",
    ],
    "mm_nutrition": [
        "protein powder India",
        "creatine supplement",
        "pre workout India",
        "whey protein",
    ],
    "mm_performance": [
        "testosterone booster natural",
        "shilajit benefits",
        "ashwagandha for men",
        "stamina supplements",
    ],
    "mm_skin": [
        "men face wash",
        "men moisturizer",
        "charcoal face wash",
    ],
    # Be Bodywise
    "bw_hair": [
        "women hair fall",
        "PCOS hair loss",
        "biotin for women",
        "hair growth serum women",
        "postpartum hair loss",
    ],
    "bw_face": [
        "vitamin c serum",
        "retinol serum India",
        "niacinamide serum",
        "anti aging cream",
        "acne treatment",
    ],
    "bw_body": [
        "body lotion",
        "intimate hygiene women",
        "body wash women",
    ],
    "bw_health": [
        "women multivitamin",
        "iron supplements women",
        "calcium supplements",
        "PCOS supplements",
    ],
    # Little Joys
    "lj_kids": [
        "kids vitamins India",
        "immunity gummies kids",
        "calcium for kids",
        "children supplements",
    ],
    # Root Labs
    "rl_ayurveda": [
        "ayurvedic supplements",
        "triphala benefits",
        "chyawanprash",
        "ayurvedic immunity",
    ],
    # Generic fallbacks
    "hair_loss": [
        "hair fall solution",
        "hair growth serum",
        "anti hair loss",
        "minoxidil India",
        "biotin for hair",
    ],
    "acne": [
        "acne treatment",
        "pimple cream",
        "salicylic acid",
        "niacinamide serum",
        "acne face wash",
    ],
}


class GoogleTrendsScraper:
    """Fetches Google Trends data using pytrends with aggressive rate limiting."""

    def __init__(self):
        self._pytrends = None
        self._last_request = 0
        self._min_delay = 5.0  # Increased delay between requests
        self._request_count = 0

    def _get_client(self):
        """Lazy-initialize pytrends client with browser-like headers."""
        if self._pytrends is None:
            from pytrends.request import TrendReq
            # Use browser-like headers to avoid rate limiting
            self._pytrends = TrendReq(
                hl="en-IN", 
                tz=330,
                timeout=(15, 45),
                requests_args={
                    'headers': {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                        'Accept': 'application/json, text/plain, */*',
                        'Accept-Language': 'en-US,en;q=0.9',
                        'Accept-Encoding': 'gzip, deflate, br',
                    }
                }
            )
        return self._pytrends

    def _reset_client(self):
        """Reset client to get fresh session."""
        self._pytrends = None

    def _rate_limit(self):
        """Enforce aggressive rate limiting between requests."""
        now = time.time()
        elapsed = now - self._last_request
        # Increase delay after every few requests
        adaptive_delay = self._min_delay + (self._request_count // 3) * 2
        if elapsed < adaptive_delay:
            sleep_time = adaptive_delay - elapsed + random.uniform(1.0, 3.0)
            logger.debug(f"[google_trends] Rate limiting: sleeping {sleep_time:.1f}s")
            time.sleep(sleep_time)
        self._last_request = time.time()
        self._request_count += 1

    def fetch_trends(self, category: str) -> List[TrendData]:
        """Fetch Google Trends data for a category's keywords."""
        keywords = TREND_KEYWORDS.get(category, TREND_KEYWORDS.get("hair_loss", [category]))
        results: List[TrendData] = []
        pytrends = self._get_client()

        logger.info(f"[google_trends] Fetching trends for {len(keywords)} keywords in '{category}'")

        # Process in batches of 5 (pytrends limit)
        for i in range(0, len(keywords), 5):
            batch = keywords[i : i + 5]
            max_retries = 3
            
            for attempt in range(max_retries):
                try:
                    self._rate_limit()
                    pytrends.build_payload(batch, cat=0, timeframe="today 12-m", geo="IN")

                    # Interest over time
                    iot = pytrends.interest_over_time()
                    if iot.empty:
                        logger.warning(f"No trend data returned for: {batch}")
                        break  # Skip this batch, move to next

                    for kw in batch:
                        if kw not in iot.columns:
                            continue

                        series = iot[kw]
                        interest_data = {
                            str(date.date()): float(val)
                            for date, val in series.items()
                        }
                        
                        # Current interest (latest value)
                        current_interest = float(series.iloc[-1]) if len(series) > 0 else 0

                        # Calculate growth rate (last 3 months vs previous 3 months)
                        values = list(series.values)
                        mid = len(values) // 2
                        recent = values[mid:]
                        older = values[:mid]
                        avg_recent = sum(recent) / len(recent) if recent else 0
                        avg_older = sum(older) / len(older) if older else 1
                        growth_rate = (
                            (avg_recent - avg_older) / avg_older if avg_older > 0 else 0
                        )

                        # Skip related queries to avoid rate limiting
                        # Can be re-enabled later with caching
                        related = []

                        results.append(
                            TrendData(
                                keyword=kw,
                                interest_over_time=interest_data,
                                related_queries=related,
                                regional_interest={},  # Skip regional to reduce API calls
                                growth_rate=growth_rate,
                                current_interest=current_interest,
                            )
                        )

                        logger.info(f"Trends: '{kw}' interest={current_interest}, growth={growth_rate:.2%}")
                    
                    break  # Success, exit retry loop

                except Exception as e:
                    error_msg = str(e).lower()
                    if "429" in error_msg or "rate" in error_msg or "too many" in error_msg:
                        wait_time = (attempt + 1) * 10 + random.uniform(5, 10)
                        logger.warning(f"Rate limited, waiting {wait_time:.1f}s before retry {attempt + 1}/{max_retries}")
                        time.sleep(wait_time)
                        # Reset client to get fresh session
                        self._reset_client()
                        pytrends = self._get_client()
                    else:
                        logger.error(f"Error fetching trends for {batch}: {e}")
                        break  # Non-rate-limit error, skip batch

        # If rate limited and got no results, return demo data
        if not results:
            logger.warning(f"[google_trends] Rate limited - returning demo data for '{category}'")
            results = self._get_demo_data(category)

        logger.info(f"[google_trends] Fetched {len(results)} trend results for '{category}'")
        return results

    def _get_demo_data(self, category: str) -> List[TrendData]:
        """Return realistic demo data when rate limited."""
        keywords = TREND_KEYWORDS.get(category, TREND_KEYWORDS.get("mm_hair", [category]))[:5]
        results = []
        
        # Generate realistic trend patterns
        base_interests = [65, 72, 58, 80, 45]  # Varied base interests
        growth_rates = [0.15, 0.08, -0.05, 0.22, 0.03]  # Mixed growth
        
        for i, kw in enumerate(keywords):
            base = base_interests[i % len(base_interests)]
            growth = growth_rates[i % len(growth_rates)]
            
            # Generate 12 months of data with realistic fluctuation
            import datetime
            interest_data = {}
            for m in range(12):
                date = datetime.date.today() - datetime.timedelta(days=30 * (11 - m))
                # Add trend + seasonal variation + noise
                value = base * (1 + growth * (m / 12)) + random.uniform(-5, 5)
                value = max(0, min(100, value))
                interest_data[str(date)] = round(value, 1)
            
            results.append(
                TrendData(
                    keyword=kw,
                    interest_over_time=interest_data,
                    related_queries=[],  # Demo mode
                    regional_interest={},
                    growth_rate=growth,
                    current_interest=base * (1 + growth),
                    is_demo=True  # Flag as demo data
                )
            )
        
        return results

    async def run(self, category: str) -> List[TrendData]:
        """Public entry point."""
        logger.info(f"[google_trends] Fetching trends for '{category}'")
        return self.fetch_trends(category)
