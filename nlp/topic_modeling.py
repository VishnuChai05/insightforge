"""
Project Prism — Topic Modeling

Uses BERTopic for automatic topic discovery from consumer reviews.
"""

import logging
from typing import Dict, List, Optional, Tuple

from models import ReviewData

logger = logging.getLogger("Project Prism.nlp.topic_modeling")


class TopicModeler:
    """
    Discovers topics from consumer reviews using BERTopic.

    Topics represent common themes in consumer discussions
    (complaints, praise, product attributes, etc.).
    """

    def __init__(
        self,
        min_topic_size: int = 5,
        nr_topics: Optional[int] = None,
        embedding_model: str = "all-MiniLM-L6-v2",
    ):
        self.min_topic_size = min_topic_size
        self.nr_topics = nr_topics
        self.embedding_model = embedding_model
        self._model = None

    def _get_model(self):
        """Lazy-load BERTopic model."""
        if self._model is None:
            logger.info("Initializing BERTopic model...")
            from bertopic import BERTopic

            self._model = BERTopic(
                embedding_model=self.embedding_model,
                min_topic_size=self.min_topic_size,
                nr_topics=self.nr_topics,
                verbose=False,
            )
        return self._model

    def fit_transform(
        self, reviews: List[ReviewData]
    ) -> Tuple[List[int], Dict[int, List[str]]]:
        """
        Fit the topic model on review texts and return topic assignments.

        Args:
            reviews: List of ReviewData to analyze.

        Returns:
            Tuple of (topic_labels_per_review, topic_keywords_dict)
        """
        texts = [r.review_text for r in reviews]
        if len(texts) < self.min_topic_size:
            logger.warning(
                f"Too few reviews ({len(texts)}) for topic modeling "
                f"(min={self.min_topic_size})"
            )
            return [0] * len(texts), {0: ["insufficient_data"]}

        model = self._get_model()
        topics, probs = model.fit_transform(texts)

        # Extract topic keywords
        topic_info = model.get_topic_info()
        topic_keywords: Dict[int, List[str]] = {}
        for _, row in topic_info.iterrows():
            topic_id = row["Topic"]
            if topic_id == -1:
                continue
            topic_words = model.get_topic(topic_id)
            if topic_words:
                topic_keywords[topic_id] = [w for w, _ in topic_words[:10]]

        logger.info(
            f"Topic modeling: found {len(topic_keywords)} topics from {len(texts)} reviews"
        )
        return topics, topic_keywords

    def get_representative_docs(
        self, reviews: List[ReviewData], topics: List[int], topic_id: int, n: int = 5
    ) -> List[str]:
        """Get representative review texts for a topic."""
        docs = []
        for review, t in zip(reviews, topics):
            if t == topic_id:
                docs.append(review.review_text)
                if len(docs) >= n:
                    break
        return docs
