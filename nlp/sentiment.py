"""
Project Prism — Sentiment Analysis

Provides positive/negative/neutral sentiment scoring with intensity.
"""

import logging
from typing import List

from models import ReviewData, SentimentLabel, SentimentResult

logger = logging.getLogger("Project Prism.nlp.sentiment")


class SentimentAnalyzer:
    """
    Sentiment analysis using HuggingFace transformers.

    Uses a pre-trained sentiment model. Loads lazily to save memory.
    """

    def __init__(self, model_name: str = "cardiffnlp/twitter-roberta-base-sentiment-latest"):
        self.model_name = model_name
        self._pipeline = None

    def _get_pipeline(self):
        """Lazy-load the sentiment analysis pipeline."""
        if self._pipeline is None:
            logger.info(f"Loading sentiment model: {self.model_name}")
            from transformers import pipeline

            self._pipeline = pipeline(
                "sentiment-analysis",
                model=self.model_name,
                top_k=None,
                truncation=True,
                max_length=512,
            )
        return self._pipeline

    def _map_label(self, label: str) -> SentimentLabel:
        """Map model output labels to our enum."""
        label = label.lower()
        if "positive" in label or label in ("pos", "label_2"):
            return SentimentLabel.POSITIVE
        elif "negative" in label or label in ("neg", "label_0"):
            return SentimentLabel.NEGATIVE
        return SentimentLabel.NEUTRAL

    def analyze(self, text: str) -> SentimentResult:
        """Analyze sentiment of a single text."""
        pipe = self._get_pipeline()

        try:
            results = pipe(text[:512])  # Truncate for model limit
            if isinstance(results, list) and len(results) > 0:
                # results is [[{label, score}, ...]]
                if isinstance(results[0], list):
                    results = results[0]

                # Find the top label
                best = max(results, key=lambda x: x["score"])
                label = self._map_label(best["label"])
                score = best["score"]

                # Compute polarity score (-1 to 1)
                if label == SentimentLabel.POSITIVE:
                    polarity = score
                elif label == SentimentLabel.NEGATIVE:
                    polarity = -score
                else:
                    polarity = 0.0

                # Intensity is the absolute confidence
                intensity = score

                return SentimentResult(
                    text=text[:200],
                    label=label,
                    score=polarity,
                    intensity=intensity,
                )
        except Exception as e:
            logger.error(f"Sentiment analysis error: {e}")

        return SentimentResult(
            text=text[:200],
            label=SentimentLabel.NEUTRAL,
            score=0.0,
            intensity=0.0,
        )

    def analyze_batch(self, reviews: List[ReviewData]) -> List[SentimentResult]:
        """Analyze sentiment for a batch of reviews."""
        logger.info(f"Analyzing sentiment for {len(reviews)} reviews")
        results = []
        for review in reviews:
            result = self.analyze(review.review_text)
            results.append(result)
        logger.info(
            f"Sentiment analysis complete: "
            f"pos={sum(1 for r in results if r.label == SentimentLabel.POSITIVE)}, "
            f"neg={sum(1 for r in results if r.label == SentimentLabel.NEGATIVE)}, "
            f"neu={sum(1 for r in results if r.label == SentimentLabel.NEUTRAL)}"
        )
        return results
