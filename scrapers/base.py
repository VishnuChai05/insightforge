"""
Project Prism — Base Scraper

Abstract base class for all platform scrapers.
Provides rate-limiting, retry logic, and robots.txt compliance.
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import aiohttp

from config.settings import settings
from models import DataSource, ReviewData

logger = logging.getLogger("Project Prism.scrapers")


class BaseScraper(ABC):
    """Abstract base class for all Project Prism scrapers."""

    source: DataSource
    base_url: str = ""

    def __init__(self):
        self.rate_limit = settings.scraping.rate_limit
        self.max_retries = settings.scraping.max_retries
        self.timeout = settings.scraping.timeout
        self.user_agent = settings.scraping.user_agent
        self.respect_robots = settings.scraping.respect_robots
        self._last_request_time: float = 0.0
        self._robot_parser: Optional[RobotFileParser] = None

    # ── Rate Limiting ──────────────────────────────

    async def _wait_for_rate_limit(self):
        """Enforce minimum delay between requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_limit:
            await asyncio.sleep(self.rate_limit - elapsed)
        self._last_request_time = time.time()

    # ── Robots.txt ─────────────────────────────────

    def _check_robots(self, url: str) -> bool:
        """Check if scraping this URL is allowed by robots.txt."""
        if not self.respect_robots:
            return True

        if self._robot_parser is None:
            parsed = urlparse(url)
            robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
            self._robot_parser = RobotFileParser()
            self._robot_parser.set_url(robots_url)
            try:
                self._robot_parser.read()
            except Exception:
                logger.warning(f"Could not fetch robots.txt from {robots_url}")
                return True

        return self._robot_parser.can_fetch(self.user_agent, url)

    # ── HTTP Fetch with Retries ────────────────────

    async def fetch(
        self, url: str, session: aiohttp.ClientSession, params: Optional[Dict] = None
    ) -> Optional[str]:
        """Fetch a URL with rate-limiting and retry logic."""
        if not self._check_robots(url):
            logger.info(f"Blocked by robots.txt: {url}")
            return None

        headers = {"User-Agent": self.user_agent}

        for attempt in range(1, self.max_retries + 1):
            await self._wait_for_rate_limit()
            try:
                async with session.get(
                    url,
                    headers=headers,
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=self.timeout),
                ) as response:
                    if response.status == 200:
                        return await response.text()
                    elif response.status == 429:
                        wait = 2 ** attempt
                        logger.warning(
                            f"Rate limited on {url}, waiting {wait}s (attempt {attempt})"
                        )
                        await asyncio.sleep(wait)
                    else:
                        logger.warning(
                            f"HTTP {response.status} for {url} (attempt {attempt})"
                        )
            except asyncio.TimeoutError:
                logger.warning(f"Timeout for {url} (attempt {attempt})")
            except Exception as e:
                logger.error(f"Error fetching {url}: {e} (attempt {attempt})")

        logger.error(f"Failed to fetch {url} after {self.max_retries} retries")
        return None

    # ── Abstract Methods ───────────────────────────

    @abstractmethod
    async def scrape_reviews(
        self, category: str, max_pages: int = 5
    ) -> List[ReviewData]:
        """Scrape reviews for a given product category.

        Args:
            category: Product category to scrape (e.g., 'hair_loss', 'acne').
            max_pages: Maximum number of pages to scrape.

        Returns:
            List of ReviewData objects.
        """
        ...

    @abstractmethod
    def get_search_urls(self, category: str) -> List[str]:
        """Generate search URLs for a category.

        Args:
            category: Product category.

        Returns:
            List of URLs to scrape.
        """
        ...

    # ── Utility ────────────────────────────────────

    async def run(self, category: str, max_pages: int = 5) -> List[ReviewData]:
        """Public entry point — scrape reviews for a category."""
        logger.info(
            f"[{self.source.value}] Scraping category='{category}' (max_pages={max_pages})"
        )
        try:
            results = await self.scrape_reviews(category, max_pages)
            logger.info(
                f"[{self.source.value}] Scraped {len(results)} reviews for '{category}'"
            )
            return results
        except Exception as e:
            logger.error(f"[{self.source.value}] Scraping failed: {e}")
            return []
