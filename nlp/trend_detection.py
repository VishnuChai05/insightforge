"""
Project Prism — Trend Detection

Calculates growth rates of complaint topics over time.
Flags accelerating negative trends as opportunities.
"""

import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

from models import ReviewData, SentimentLabel, SentimentResult

logger = logging.getLogger("Project Prism.nlp.trend_detection")


class TrendDetector:
    """
    Detects growth trends in complaint topics.

    Compares complaint frequency in recent period vs older period
    to identify accelerating dissatisfaction.
    """

    def __init__(self, lookback_days: int = 180, split_ratio: float = 0.5):
        self.lookback_days = lookback_days
        self.split_ratio = split_ratio

    def compute_growth_rate(
        self,
        reviews: List[ReviewData],
        sentiments: List[SentimentResult],
    ) -> float:
        """
        Compute overall growth rate of negative sentiment.

        Splits reviews into older/recent halves and compares
        negative sentiment frequency.
        """
        if not reviews:
            return 0.0

        # Split by time if dates available, otherwise by position
        dated_reviews = [
            (r, s)
            for r, s in zip(reviews, sentiments)
            if r.review_date is not None
        ]

        if len(dated_reviews) > 5:
            dated_reviews.sort(key=lambda x: x[0].review_date)
            mid = int(len(dated_reviews) * self.split_ratio)
            older = dated_reviews[:mid]
            recent = dated_reviews[mid:]
        else:
            mid = len(sentiments) // 2
            older = list(zip(reviews[:mid], sentiments[:mid]))
            recent = list(zip(reviews[mid:], sentiments[mid:]))

        if not older or not recent:
            return 0.0

        older_neg = sum(
            1 for _, s in older if s.label == SentimentLabel.NEGATIVE
        ) / len(older)
        recent_neg = sum(
            1 for _, s in recent if s.label == SentimentLabel.NEGATIVE
        ) / len(recent)

        if older_neg == 0:
            return 1.0 if recent_neg > 0 else 0.0

        growth_rate = (recent_neg - older_neg) / older_neg
        return growth_rate

    def compute_topic_growth_rates(
        self,
        reviews: List[ReviewData],
        sentiments: List[SentimentResult],
        topic_labels: List[int],
    ) -> Dict[int, float]:
        """
        Compute growth rate for each topic cluster.

        Returns:
            Dict mapping topic_id → growth_rate.
        """
        topic_reviews: Dict[int, List[Tuple[ReviewData, SentimentResult]]] = defaultdict(list)
        for review, sentiment, topic in zip(reviews, sentiments, topic_labels):
            if topic != -1:
                topic_reviews[topic].append((review, sentiment))

        topic_growth: Dict[int, float] = {}
        for topic_id, pairs in topic_reviews.items():
            reviews_list = [p[0] for p in pairs]
            sentiments_list = [p[1] for p in pairs]
            rate = self.compute_growth_rate(reviews_list, sentiments_list)
            topic_growth[topic_id] = rate
            logger.debug(f"Topic {topic_id}: growth_rate={rate:.3f}")

        # Sort by growth rate descending
        sorted_topics = sorted(topic_growth.items(), key=lambda x: x[1], reverse=True)
        logger.info(
            f"Trend detection: {len(sorted_topics)} topics analyzed, "
            f"top growth = {sorted_topics[0][1]:.3f}" if sorted_topics else "no topics"
        )

        return topic_growth

    def get_accelerating_complaints(
        self,
        topic_growth: Dict[int, float],
        threshold: float = 0.1,
    ) -> List[int]:
        """Return topic IDs with growth rate above threshold."""
        accelerating = [
            topic_id
            for topic_id, rate in topic_growth.items()
            if rate > threshold
        ]
        logger.info(
            f"Found {len(accelerating)} accelerating complaint topics (threshold={threshold})"
        )
        return accelerating
