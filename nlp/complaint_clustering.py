"""
Project Prism — Complaint Clustering Engine

Combines NLP outputs (sentiment, topics, embeddings, trends)
to create structured complaint clusters with metadata.
"""

import logging
from collections import defaultdict
from typing import Dict, List

import numpy as np

from models import (
    ComplaintCluster,
    DataSource,
    ReviewData,
    SentimentLabel,
    SentimentResult,
)
from nlp.sentiment import SentimentAnalyzer
from nlp.aspect_sentiment import AspectSentimentAnalyzer
from nlp.topic_modeling import TopicModeler
from nlp.clustering import EmbeddingClusterer
from nlp.trend_detection import TrendDetector

logger = logging.getLogger("Project Prism.nlp.complaint_clustering")


class ComplaintClusteringEngine:
    """
    Central NLP engine that orchestrates all NLP components
    and produces structured complaint clusters.
    """

    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()
        self.aspect_analyzer = AspectSentimentAnalyzer()
        self.topic_modeler = TopicModeler()
        self.clusterer = EmbeddingClusterer()
        self.trend_detector = TrendDetector()

    def run(self, reviews: List[ReviewData]) -> List[ComplaintCluster]:
        """
        Full NLP pipeline: analyze reviews and produce complaint clusters.

        Steps:
        1. Sentiment analysis
        2. Topic modeling
        3. Embedding-based clustering
        4. Trend detection
        5. Combine into structured clusters

        Args:
            reviews: Cleaned review data.

        Returns:
            List of ComplaintCluster with metadata.
        """
        if not reviews:
            logger.warning("No reviews to cluster")
            return []

        logger.info(f"Starting complaint clustering for {len(reviews)} reviews")

        # 1. Sentiment Analysis
        logger.info("Step 1/4: Sentiment analysis...")
        sentiments = self.sentiment_analyzer.analyze_batch(reviews)

        # 2. Topic Modeling
        logger.info("Step 2/4: Topic modeling...")
        topic_labels, topic_keywords = self.topic_modeler.fit_transform(reviews)

        # 3. Trend Detection
        logger.info("Step 3/4: Trend detection...")
        topic_growth = self.trend_detector.compute_topic_growth_rates(
            reviews, sentiments, topic_labels
        )

        # 4. Build Complaint Clusters
        logger.info("Step 4/4: Building complaint clusters...")
        clusters = self._build_clusters(
            reviews, sentiments, topic_labels, topic_keywords, topic_growth
        )

        # Sort by opportunity potential (high complaints + high growth + high negativity)
        clusters.sort(
            key=lambda c: c.complaint_count * (1 + c.growth_rate) * c.avg_sentiment_intensity,
            reverse=True,
        )

        # Assign IDs
        for i, cluster in enumerate(clusters):
            cluster.cluster_id = i

        logger.info(f"Complaint clustering complete: {len(clusters)} clusters")
        return clusters

    def _build_clusters(
        self,
        reviews: List[ReviewData],
        sentiments: List[SentimentResult],
        topic_labels: List[int],
        topic_keywords: Dict[int, List[str]],
        topic_growth: Dict[int, float],
    ) -> List[ComplaintCluster]:
        """Build structured complaint clusters from NLP outputs."""
        # Group by topic
        topic_groups: Dict[int, List[int]] = defaultdict(list)
        for idx, topic in enumerate(topic_labels):
            if topic != -1:
                topic_groups[topic].append(idx)

        clusters: List[ComplaintCluster] = []
        for topic_id, indices in topic_groups.items():
            # Get reviews and sentiments for this topic
            topic_reviews = [reviews[i] for i in indices]
            topic_sentiments = [sentiments[i] for i in indices]

            # Focus on negative-leaning clusters
            neg_sentiments = [
                s for s in topic_sentiments
                if s.label == SentimentLabel.NEGATIVE
            ]
            neg_ratio = len(neg_sentiments) / len(topic_sentiments) if topic_sentiments else 0

            # Average sentiment intensity (for negative ones)
            avg_intensity = 0.0
            if neg_sentiments:
                avg_intensity = sum(s.intensity for s in neg_sentiments) / len(neg_sentiments)

            # Keywords
            keywords = topic_keywords.get(topic_id, [])

            # Generate topic label from keywords
            topic_label = " + ".join(keywords[:3]) if keywords else f"Topic {topic_id}"

            # Representative texts (most negative)
            sorted_by_neg = sorted(
                zip(topic_reviews, topic_sentiments),
                key=lambda x: x[1].score,
            )
            representative = [r.review_text[:200] for r, _ in sorted_by_neg[:5]]

            # Data sources
            sources = list(set(r.source for r in topic_reviews))

            # Growth rate
            growth_rate = topic_growth.get(topic_id, 0.0)

            clusters.append(
                ComplaintCluster(
                    cluster_id=topic_id,
                    topic_label=topic_label,
                    keywords=keywords,
                    complaint_count=len(indices),
                    avg_sentiment_intensity=avg_intensity,
                    growth_rate=growth_rate,
                    representative_texts=representative,
                    sources=sources,
                )
            )

        return clusters
