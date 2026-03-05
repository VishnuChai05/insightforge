"""
Project Prism — Scraping Orchestrator

Coordinates all scrapers, runs them concurrently with rate-limiting,
and aggregates results.
"""

import asyncio
import logging
from typing import Dict, List, Tuple

import aiohttp

from config.settings import settings
from models import ReviewData, SupplierData, TrendData
from scrapers.reddit import RedditScraper
from scrapers.google_trends import GoogleTrendsScraper
from scrapers.supplier_scrapers import (
    AlibabaScraper,
    IndiaMartScraper,
    TradeIndiaScraper,
)

logger = logging.getLogger("Project Prism.scrapers.orchestrator")


class ScrapingResult:
    """Container for all scraping results."""

    def __init__(self):
        self.reviews: List[ReviewData] = []
        self.trends: List[TrendData] = []
        self.suppliers: List[SupplierData] = []

    @property
    def total_items(self) -> int:
        return len(self.reviews) + len(self.trends) + len(self.suppliers)

    def summary(self) -> Dict[str, int]:
        return {
            "reviews": len(self.reviews),
            "trends": len(self.trends),
            "suppliers": len(self.suppliers),
        }


class ScrapingOrchestrator:
    """
    Runs all scrapers concurrently and aggregates results.

    Usage:
        orchestrator = ScrapingOrchestrator()
        results = await orchestrator.run("hair_loss")
    """

    def __init__(self):
        self.reddit = RedditScraper()
        self.google_trends = GoogleTrendsScraper()
        self.indiamart = IndiaMartScraper()
        self.tradeindia = TradeIndiaScraper()
        self.alibaba = AlibabaScraper()

    async def _scrape_reviews(self, category: str, max_pages: int = 5) -> List[ReviewData]:
        """Run all review scrapers concurrently."""
        tasks = [
            self.reddit.run(category),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_reviews: List[ReviewData] = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Scraper error: {result}")
            elif isinstance(result, list):
                all_reviews.extend(result)

        return all_reviews

    async def _scrape_trends(self, category: str) -> List[TrendData]:
        """Fetch Google Trends data."""
        try:
            return await self.google_trends.run(category)
        except Exception as e:
            logger.error(f"Trends scraper error: {e}")
            return []

    async def _scrape_suppliers(self, category: str) -> List[SupplierData]:
        """Run all supplier scrapers concurrently."""
        all_suppliers: List[SupplierData] = []
        async with aiohttp.ClientSession() as session:
            tasks = [
                self.indiamart.scrape_suppliers(category, session),
                self.tradeindia.scrape_suppliers(category, session),
                self.alibaba.scrape_suppliers(category, session),
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, Exception):
                    logger.error(f"Supplier scraper error: {result}")
                elif isinstance(result, list):
                    all_suppliers.extend(result)

        return all_suppliers

    async def run(
        self,
        category: str,
        max_pages: int = 5,
        scrape_suppliers: bool = True,
    ) -> ScrapingResult:
        """
        Run the full scraping pipeline for a category.

        Args:
            category: Product category (e.g., 'hair_loss', 'acne').
            max_pages: Max pages per review scraper.
            scrape_suppliers: Whether to also scrape supplier data.

        Returns:
            ScrapingResult with all collected data.
        """
        logger.info(f"Starting scraping orchestration for category='{category}'")
        result = ScrapingResult()

        # Run review + trends scrapers concurrently
        tasks = [
            self._scrape_reviews(category, max_pages),
            self._scrape_trends(category),
        ]
        if scrape_suppliers:
            tasks.append(self._scrape_suppliers(category))

        outputs = await asyncio.gather(*tasks, return_exceptions=True)

        # Unpack results
        if isinstance(outputs[0], list):
            result.reviews = outputs[0]
        if isinstance(outputs[1], list):
            result.trends = outputs[1]
        if scrape_suppliers and len(outputs) > 2 and isinstance(outputs[2], list):
            result.suppliers = outputs[2]

        logger.info(
            f"Scraping complete for '{category}': {result.summary()}"
        )
        return result
