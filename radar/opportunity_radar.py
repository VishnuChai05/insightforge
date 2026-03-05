"""
Project Prism — Opportunity Radar Pipeline

Main orchestrator that combines:
- Forum/review scraping
- Signal detection
- Brand matching
- Product suggestion generation

Supports both on-demand and scheduled/automated runs.
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Optional

from models import (
    OpportunityAlert,
    OpportunityRadarReport,
    ProductSuggestion,
    ReviewData,
    UrgencyLevel,
)
from radar.brand_matcher import BrandMatcher
from radar.signal_detector import SignalDetector
from radar.suggestion_generator import SuggestionGenerator
from scrapers.reddit import RedditJSONScraper

logger = logging.getLogger("Project Prism.radar.opportunity_radar")


class OpportunityRadar:
    """
    Main pipeline for detecting market opportunities and generating product suggestions.
    """

    def __init__(
        self,
        groq_api_key: Optional[str] = None,
        categories: Optional[List[str]] = None,
    ):
        self.signal_detector = SignalDetector()
        self.brand_matcher = BrandMatcher()
        self.suggestion_generator = SuggestionGenerator(groq_api_key)
        self.reddit_scraper = RedditJSONScraper()
        
        # Default categories for Mosaic Wellness brands
        self.categories = categories or [
            "mm_hair", "mm_beard", "mm_nutrition", "mm_performance",
            "bw_hair", "bw_face", "bw_health",
            "lj_kids",
            "rl_ayurveda",
        ]

    async def scrape_forum_data(
        self,
        categories: Optional[List[str]] = None,
        max_posts_per_category: int = 50,
    ) -> List[ReviewData]:
        """Scrape forum data from Reddit."""
        categories = categories or self.categories
        all_reviews = []
        
        for category in categories:
            try:
                reviews = await self.reddit_scraper.scrape(
                    category=category,
                    max_results=max_posts_per_category,
                )
                all_reviews.extend(reviews)
                logger.info(f"Scraped {len(reviews)} posts for category: {category}")
            except Exception as e:
                logger.error(f"Failed to scrape {category}: {e}")
                continue
        
        return all_reviews

    async def detect_opportunities(
        self,
        reviews: Optional[List[ReviewData]] = None,
        posts: Optional[List[dict]] = None,
        min_signal_count: int = 2,
    ) -> List[OpportunityAlert]:
        """
        Detect opportunity signals from reviews/posts.
        
        Args:
            reviews: List of ReviewData objects from scrapers
            posts: List of raw post dicts (alternative input)
            min_signal_count: Minimum signals needed to create an alert
        """
        signals = []
        
        # Extract signals from reviews
        if reviews:
            review_signals = self.signal_detector.extract_signals_from_reviews(reviews)
            signals.extend(review_signals)
            logger.info(f"Extracted {len(review_signals)} signals from {len(reviews)} reviews")
        
        # Extract signals from raw posts
        if posts:
            post_signals = self.signal_detector.extract_signals_from_posts(posts)
            signals.extend(post_signals)
            logger.info(f"Extracted {len(post_signals)} signals from {len(posts)} posts")
        
        if not signals:
            logger.warning("No signals detected from input data")
            return []
        
        # Cluster signals into opportunity alerts
        alerts = self.signal_detector.cluster_signals(
            signals,
            min_cluster_size=min_signal_count,
        )
        
        logger.info(f"Clustered into {len(alerts)} opportunity alerts")
        return alerts

    async def generate_suggestions(
        self,
        alerts: List[OpportunityAlert],
        max_suggestions: int = 5,
    ) -> List[ProductSuggestion]:
        """Generate product suggestions for top opportunities."""
        if not alerts:
            return []
        
        return await self.suggestion_generator.generate_suggestions_batch(
            alerts,
            max_suggestions=max_suggestions,
        )

    async def run_full_scan(
        self,
        categories: Optional[List[str]] = None,
        max_posts_per_category: int = 50,
        max_suggestions: int = 5,
    ) -> OpportunityRadarReport:
        """
        Run a full opportunity scan:
        1. Scrape forum data
        2. Detect signals
        3. Generate suggestions
        
        Returns complete OpportunityRadarReport.
        """
        scan_start = datetime.utcnow()
        categories = categories or self.categories
        
        logger.info(f"Starting opportunity scan for categories: {categories}")
        
        # Step 1: Scrape data
        reviews = await self.scrape_forum_data(
            categories=categories,
            max_posts_per_category=max_posts_per_category,
        )
        
        # Step 2: Detect opportunities
        alerts = await self.detect_opportunities(reviews=reviews)
        
        # Step 3: Generate suggestions for top alerts
        suggestions = await self.generate_suggestions(
            alerts,
            max_suggestions=max_suggestions,
        )
        
        scan_end = datetime.utcnow()
        
        # Calculate brand breakdown
        man_matters_count = sum(1 for a in alerts if "mm_" in a.affected_category)
        bodywise_count = sum(1 for a in alerts if "bw_" in a.affected_category)
        little_joys_count = sum(1 for a in alerts if "lj_" in a.affected_category)
        root_labs_count = sum(1 for a in alerts if "rl_" in a.affected_category)
        
        # Build report
        report = OpportunityRadarReport(
            report_id=f"radar_{scan_start.strftime('%Y%m%d_%H%M%S')}",
            generated_at=scan_end,
            period=f"{scan_start.strftime('%Y-%m-%d %H:%M')} to {scan_end.strftime('%Y-%m-%d %H:%M')}",
            total_signals_analyzed=sum(a.signal_count for a in alerts),
            opportunities_detected=len(alerts),
            high_priority_count=sum(1 for a in alerts if a.urgency in [UrgencyLevel.HIGH, UrgencyLevel.CRITICAL]),
            alerts=alerts,
            suggestions=suggestions,
            man_matters_opportunities=man_matters_count,
            bodywise_opportunities=bodywise_count,
            little_joys_opportunities=little_joys_count,
            root_labs_opportunities=root_labs_count,
        )
        
        logger.info(
            f"Scan complete: {len(alerts)} alerts, "
            f"{len(suggestions)} suggestions in "
            f"{(scan_end - scan_start).total_seconds():.1f}s"
        )
        
        return report

    def _generate_summary(
        self,
        alerts: List[OpportunityAlert],
        suggestions: List[ProductSuggestion],
    ) -> str:
        """Generate human-readable summary of the scan."""
        if not alerts:
            return "No significant opportunities detected in this scan."
        
        summary_parts = [
            f"Detected {len(alerts)} market opportunities across categories.",
        ]
        
        # Top opportunity
        if alerts:
            top = alerts[0]
            summary_parts.append(
                f"Top opportunity: {top.title} ({top.urgency.value} urgency, "
                f"{top.signal_count} signals)."
            )
        
        # Suggestions summary
        if suggestions:
            summary_parts.append(
                f"Generated {len(suggestions)} product suggestions including: "
                + ", ".join(s.product_name for s in suggestions[:3])
            )
        
        return " ".join(summary_parts)

    async def run_quick_scan(
        self,
        query: str,
        max_results: int = 20,
    ) -> OpportunityRadarReport:
        """
        Run a quick, targeted scan for a specific query/topic.
        
        Args:
            query: Specific topic to search for (e.g., "hair loss treatment")
            max_results: Maximum posts to analyze
        """
        scan_start = datetime.utcnow()
        
        logger.info(f"Running quick scan for: {query}")
        
        # Search Reddit for specific query
        # Use the query directly in subreddit search
        search_results = await self.reddit_scraper.search_subreddits(
            query=query,
            limit=max_results,
        )
        
        # Detect opportunities
        alerts = await self.detect_opportunities(posts=search_results)
        
        # Generate top suggestion
        suggestions = await self.generate_suggestions(alerts, max_suggestions=3)
        
        scan_end = datetime.utcnow()
        
        return OpportunityRadarReport(
            report_id=f"quick_{scan_start.strftime('%Y%m%d_%H%M%S')}",
            generated_at=scan_end,
            period=f"Quick scan: {query}",
            total_signals_analyzed=sum(a.signal_count for a in alerts),
            opportunities_detected=len(alerts),
            high_priority_count=sum(1 for a in alerts if a.urgency in [UrgencyLevel.HIGH, UrgencyLevel.CRITICAL]),
            alerts=alerts,
            suggestions=suggestions,
        )


# ══════════════════════════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

async def scan_for_opportunities(
    categories: Optional[List[str]] = None,
    max_suggestions: int = 5,
) -> OpportunityRadarReport:
    """Convenience function for running a full opportunity scan."""
    radar = OpportunityRadar()
    return await radar.run_full_scan(
        categories=categories,
        max_suggestions=max_suggestions,
    )


async def quick_opportunity_check(query: str) -> OpportunityRadarReport:
    """Convenience function for a quick targeted scan."""
    radar = OpportunityRadar()
    return await radar.run_quick_scan(query=query)


# ══════════════════════════════════════════════════════════════════════════════
# CLI ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    
    async def main():
        if len(sys.argv) > 1:
            # Quick scan mode
            query = " ".join(sys.argv[1:])
            report = await quick_opportunity_check(query)
        else:
            # Full scan mode
            report = await scan_for_opportunities()
        
        # Print report summary
        print("\n" + "=" * 60)
        print("OPPORTUNITY RADAR REPORT")
        print("=" * 60)
        print(f"Report ID: {report.report_id}")
        print(f"Generated: {report.generated_at}")
        print(f"Period: {report.period}")
        print(f"Total Signals: {report.total_signals_analyzed}")
        print(f"Opportunities Detected: {report.opportunities_detected}")
        
        if report.alerts:
            print("\n" + "-" * 40)
            print("TOP OPPORTUNITIES:")
            for i, alert in enumerate(report.alerts[:5], 1):
                print(f"\n{i}. {alert.title}")
                print(f"   Pain Point: {alert.pain_point}")
                print(f"   Urgency: {alert.urgency.value}")
                print(f"   Signals: {alert.signal_count}")
        
        if report.suggestions:
            print("\n" + "-" * 40)
            print("PRODUCT SUGGESTIONS:")
            for i, suggestion in enumerate(report.suggestions, 1):
                print(f"\n{i}. {suggestion.product_name}")
                print(f"   Brand: {suggestion.recommended_brand.value}")
                print(f"   Format: {suggestion.product_format}")
                print(f"   Price: ₹{suggestion.pricing.suggested_mrp_low}-{suggestion.pricing.suggested_mrp_high}")
                channels = [suggestion.marketing.primary_channel] + suggestion.marketing.secondary_channels
                print(f"   Channels: {', '.join(channels)}")
    
    asyncio.run(main())
