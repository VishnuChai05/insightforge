"""
Project Prism — Gap Detection & Opportunity Scoring

Implements the PRD formula:
    Opportunity Score = (Complaint Frequency × Growth Rate × Negative Sentiment Intensity)
                        ÷ Competition Density
"""

import logging
from typing import List

from models import (
    ComplaintCluster,
    CompetitionDensity,
    OpportunityScore,
)

logger = logging.getLogger("Project Prism.analysis.gap_detection")


class GapDetector:
    """
    Identifies market gaps by scoring unmet consumer needs.

    Uses the formula from the TRD to rank complaint clusters
    by their opportunity potential.
    """

    def score_opportunity(
        self,
        cluster: ComplaintCluster,
        competition: CompetitionDensity,
    ) -> OpportunityScore:
        """
        Calculate the opportunity score for a complaint cluster.

        Formula:
            Score = (Complaint Frequency × Growth Rate × Neg Sentiment Intensity)
                    ÷ Competition Density
        """
        # Normalize complaint frequency (log scale to handle outliers)
        import math
        complaint_freq = math.log1p(cluster.complaint_count)

        # Growth rate — add 1 to handle negatives, multiply by 2 for weight
        growth_factor = max(0.1, 1 + cluster.growth_rate)

        # Negative sentiment intensity
        neg_intensity = max(0.01, cluster.avg_sentiment_intensity)

        # Competition density — avoid division by zero
        comp_density = max(0.01, competition.density_score)

        # Final score
        score = (complaint_freq * growth_factor * neg_intensity) / comp_density

        return OpportunityScore(
            cluster=cluster,
            competition=competition,
            complaint_frequency=complaint_freq,
            growth_rate=cluster.growth_rate,
            negative_sentiment_intensity=neg_intensity,
            competition_density=comp_density,
            opportunity_score=round(score, 4),
        )

    def rank_opportunities(
        self,
        clusters: List[ComplaintCluster],
        competition_data: List[CompetitionDensity],
    ) -> List[OpportunityScore]:
        """
        Score and rank all complaint clusters by opportunity.

        Args:
            clusters: Complaint clusters from NLP engine.
            competition_data: Competition density per category.

        Returns:
            Sorted list of OpportunityScore (highest first).
        """
        if not clusters:
            logger.warning("No clusters to score")
            return []

        # Use the first competition entry as default, or create a neutral one
        default_comp = (
            competition_data[0]
            if competition_data
            else CompetitionDensity(category="unknown", density_score=1.0)
        )

        scores: List[OpportunityScore] = []
        for cluster in clusters:
            # Match competition data by category if possible
            comp = default_comp
            for cd in competition_data:
                if cd.category.lower() in cluster.topic_label.lower():
                    comp = cd
                    break

            score = self.score_opportunity(cluster, comp)
            scores.append(score)

        # Sort by opportunity score descending
        scores.sort(key=lambda s: s.opportunity_score, reverse=True)

        # Assign ranks
        for i, score in enumerate(scores):
            score.rank = i + 1

        logger.info(
            f"Gap detection: scored {len(scores)} opportunities, "
            f"top score = {scores[0].opportunity_score:.4f}" if scores else ""
        )

        return scores
