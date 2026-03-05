# Project Prism — Scrapers Package
"""
Data source scrapers for Project Prism.

Includes scrapers for:
- Social Media: Reddit, YouTube
- Forums: Quora, Health Forums
- Reviews: Trustpilot, MouthShut
- Analytics: Google Trends, News
- B2B: IndiaMART, TradeIndia, Alibaba (supplier scrapers)
"""

from .base import BaseScraper
from .reddit import RedditJSONScraper, SUBREDDIT_MAP
from .google_trends import GoogleTrendsScraper
from .social_scrapers import (
    YouTubeScraper,
    QuoraScraper,
    HealthForumsScraper,
    TrustpilotScraper,
    MouthShutScraper,
    NewsScraper,
    get_social_scraper,
    get_all_scraper_status,
)
from .supplier_scrapers import IndiaMartScraper

# All available scrapers by source ID
SCRAPER_REGISTRY = {
    "reddit": RedditJSONScraper,
    "google_trends": GoogleTrendsScraper,
    "youtube": YouTubeScraper,
    "quora": QuoraScraper,
    "healthforums": HealthForumsScraper,
    "trustpilot": TrustpilotScraper,
    "mouthshut": MouthShutScraper,
    "news": NewsScraper,
}

__all__ = [
    "BaseScraper",
    "RedditJSONScraper",
    "GoogleTrendsScraper",
    "YouTubeScraper",
    "QuoraScraper",
    "HealthForumsScraper",
    "TrustpilotScraper",
    "MouthShutScraper",
    "NewsScraper",
    "SUBREDDIT_MAP",
    "SCRAPER_REGISTRY",
    "get_social_scraper",
    "get_all_scraper_status",
]