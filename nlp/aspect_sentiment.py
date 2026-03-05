"""
Project Prism — Aspect-Based Sentiment Analysis

Extracts (aspect, sentiment, intensity) tuples from consumer reviews.
Example: "texture is awful but smell is nice" → [("texture", negative, 0.9), ("smell", positive, 0.8)]
"""

import logging
import re
from typing import List

from models import AspectSentiment, ReviewData, SentimentLabel

logger = logging.getLogger("Project Prism.nlp.aspect_sentiment")

# Common product aspects for wellness/personal care
ASPECT_KEYWORDS = {
    "texture": ["texture", "consistency", "thick", "thin", "greasy", "oily", "sticky"],
    "smell": ["smell", "fragrance", "scent", "odor", "aroma"],
    "price": ["price", "expensive", "cheap", "value", "worth", "costly", "affordable"],
    "effectiveness": ["works", "effective", "results", "improvement", "no effect", "useless", "miracle"],
    "ingredients": ["ingredients", "chemical", "natural", "organic", "paraben", "sulfate", "harsh"],
    "packaging": ["packaging", "bottle", "tube", "pump", "leak", "dispenser"],
    "side_effects": ["side effect", "irritation", "rash", "breakout", "allergy", "burning", "itching"],
    "hair_fall": ["hair fall", "hair loss", "shedding", "thinning", "bald"],
    "hair_growth": ["hair growth", "regrowth", "new hair", "baby hair", "volume"],
    "acne": ["acne", "pimple", "breakout", "zit", "blackhead", "whitehead"],
    "skin_texture": ["skin texture", "smooth", "roughness", "glow", "dull"],
    "hydration": ["hydration", "moisturize", "dry", "dryness", "flaky"],
    "absorption": ["absorb", "absorption", "soak", "penetrate"],
}

# Simple sentiment words for aspect-level analysis
POSITIVE_WORDS = {
    "good", "great", "excellent", "love", "amazing", "best", "nice", "wonderful",
    "fantastic", "perfect", "awesome", "recommend", "works", "effective", "improved",
    "smooth", "soft", "clean", "fresh", "gentle", "natural", "worth", "helpful",
}

NEGATIVE_WORDS = {
    "bad", "worst", "terrible", "horrible", "hate", "awful", "useless", "waste",
    "expensive", "harsh", "irritation", "rash", "breakout", "allergy", "burning",
    "itching", "no effect", "nothing", "fake", "scam", "rubbish", "disappointing",
    "sticky", "greasy", "smelly", "dull", "dry", "damaged", "rough", "chemical",
}


class AspectSentimentAnalyzer:
    """Extracts aspect-level sentiments from product reviews."""

    def _find_aspects(self, text: str) -> List[str]:
        """Find which aspects are mentioned in the text."""
        lower = text.lower()
        found = []
        for aspect, keywords in ASPECT_KEYWORDS.items():
            for kw in keywords:
                if kw in lower:
                    found.append(aspect)
                    break
        return found

    def _analyze_aspect_sentiment(self, text: str, aspect: str) -> AspectSentiment:
        """Determine sentiment for a specific aspect in the text."""
        lower = text.lower()

        # Find sentences containing the aspect
        sentences = re.split(r"[.!?]", lower)
        aspect_sentences = []
        for kw in ASPECT_KEYWORDS.get(aspect, []):
            for s in sentences:
                if kw in s:
                    aspect_sentences.append(s)

        if not aspect_sentences:
            aspect_sentences = [lower]

        # Count positive/negative words in those sentences
        context = " ".join(aspect_sentences)
        pos_count = sum(1 for w in POSITIVE_WORDS if w in context)
        neg_count = sum(1 for w in NEGATIVE_WORDS if w in context)

        # Check for negation
        negation_words = ["not", "no", "don't", "doesn't", "didn't", "never", "hardly"]
        has_negation = any(nw in context for nw in negation_words)

        if has_negation:
            pos_count, neg_count = neg_count, pos_count

        total = pos_count + neg_count
        if total == 0:
            label = SentimentLabel.NEUTRAL
            intensity = 0.3
        elif pos_count > neg_count:
            label = SentimentLabel.POSITIVE
            intensity = min(pos_count / total, 1.0)
        else:
            label = SentimentLabel.NEGATIVE
            intensity = min(neg_count / total, 1.0)

        # Extract evidence snippet
        evidence = aspect_sentences[0][:150] if aspect_sentences else ""

        return AspectSentiment(
            aspect=aspect,
            sentiment=label,
            intensity=intensity,
            evidence=evidence.strip(),
        )

    def analyze(self, text: str) -> List[AspectSentiment]:
        """Extract all aspect sentiments from a text."""
        aspects = self._find_aspects(text)
        results = []
        for aspect in aspects:
            result = self._analyze_aspect_sentiment(text, aspect)
            results.append(result)
        return results

    def analyze_batch(self, reviews: List[ReviewData]) -> List[List[AspectSentiment]]:
        """Analyze aspects for a batch of reviews."""
        logger.info(f"Aspect sentiment analysis for {len(reviews)} reviews")
        all_results = []
        for review in reviews:
            results = self.analyze(review.review_text)
            all_results.append(results)

        # Log summary
        total_aspects = sum(len(r) for r in all_results)
        logger.info(f"Found {total_aspects} aspect-sentiment pairs across {len(reviews)} reviews")
        return all_results
