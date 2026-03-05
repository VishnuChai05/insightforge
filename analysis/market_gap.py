"""
Project Prism — Market Gap Analysis

Combines gap detection + competition analysis into ranked opportunity list.
"""

import logging
from typing import List

from models import ComplaintCluster, CompetitionDensity, OpportunityScore, ReviewData
from analysis.gap_detection import GapDetector
from analysis.competition import CompetitionAnalyzer

logger = logging.getLogger("Project Prism.analysis.market_gap")


class MarketGapAnalyzer:
    """
    Full market gap analysis pipeline.

    Combines competition analysis with gap detection scoring.
    """

    def __init__(self):
        self.gap_detector = GapDetector()
        self.competition_analyzer = CompetitionAnalyzer()

    def analyze(
        self,
        category: str,
        clusters: List[ComplaintCluster],
        reviews: List[ReviewData],
        trend_keywords: List[str] = None,
    ) -> List[OpportunityScore]:
        """
        Run full market gap analysis.

        Args:
            category: Product category.
            clusters: Complaint clusters from NLP engine.
            reviews: All cleaned reviews for competition analysis.
            trend_keywords: Google Trends keywords for keyword saturation.

        Returns:
            Ranked list of opportunities.
        """
        logger.info(f"Starting market gap analysis for '{category}'")

        # Competition analysis
        competition = self.competition_analyzer.analyze(
            category, reviews, trend_keywords
        )

        # Score and rank opportunities
        opportunities = self.gap_detector.rank_opportunities(
            clusters, [competition]
        )

        # Log top opportunities
        for opp in opportunities[:5]:
            logger.info(
                f"  #{opp.rank} {opp.cluster.topic_label}: "
                f"score={opp.opportunity_score:.4f} "
                f"(complaints={opp.cluster.complaint_count}, "
                f"growth={opp.growth_rate:.2f})"
            )

        return opportunities
