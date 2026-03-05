"""
Project Prism — Data Cleaning Pipeline

Text normalization, deduplication, language detection, and spam filtering.
"""

import hashlib
import logging
import re
from typing import List, Set

from models import ReviewData

logger = logging.getLogger("Project Prism.pipeline")


class DataCleaner:
    """Cleans and normalizes scraped review data."""

    def __init__(self):
        self._seen_hashes: Set[str] = set()

    def _normalize_text(self, text: str) -> str:
        """Normalize text: strip extra whitespace, fix encoding artifacts."""
        # Remove excessive whitespace
        text = re.sub(r"\s+", " ", text).strip()
        # Remove HTML tags if any leaked through
        text = re.sub(r"<[^>]+>", "", text)
        # Remove URLs
        text = re.sub(r"https?://\S+", "", text)
        # Fix common encoding issues
        text = text.encode("utf-8", errors="ignore").decode("utf-8")
        return text

    def _compute_hash(self, text: str) -> str:
        """Compute a hash for deduplication."""
        normalized = text.lower().strip()
        return hashlib.md5(normalized.encode("utf-8")).hexdigest()

    def _is_duplicate(self, text: str) -> bool:
        """Check if this text has been seen before."""
        h = self._compute_hash(text)
        if h in self._seen_hashes:
            return True
        self._seen_hashes.add(h)
        return False

    def _is_spam(self, text: str) -> bool:
        """Detect likely spam reviews."""
        lower = text.lower()

        # Too short to be useful
        if len(text) < 15:
            return True

        # Excessive repetition
        words = lower.split()
        if len(words) > 3:
            unique_ratio = len(set(words)) / len(words)
            if unique_ratio < 0.3:
                return True

        # Spam indicators
        spam_patterns = [
            r"buy now",
            r"click here",
            r"www\.\S+\.\S+",
            r"free shipping",
            r"order today",
            r"best price guaranteed",
        ]
        for pattern in spam_patterns:
            if re.search(pattern, lower):
                return True

        return False

    def _detect_language(self, text: str) -> str:
        """Simple language detection — English vs Hindi vs other.

        For production, use langdetect or fasttext.
        This is a lightweight heuristic for Phase 1.
        """
        # Check for Devanagari script (Hindi)
        devanagari_count = len(re.findall(r"[\u0900-\u097F]", text))
        latin_count = len(re.findall(r"[a-zA-Z]", text))

        if devanagari_count > latin_count:
            return "hi"
        elif latin_count > 5:
            return "en"
        else:
            return "unknown"

    def clean(
        self,
        reviews: List[ReviewData],
        allowed_languages: List[str] = None,
        remove_spam: bool = True,
        deduplicate: bool = True,
    ) -> List[ReviewData]:
        """
        Clean a list of reviews.

        Args:
            reviews: Raw review data.
            allowed_languages: Languages to keep (default: en, hi).
            remove_spam: Whether to filter spam.
            deduplicate: Whether to remove duplicates.

        Returns:
            Cleaned list of ReviewData.
        """
        if allowed_languages is None:
            allowed_languages = ["en", "hi"]

        self._seen_hashes.clear()
        cleaned: List[ReviewData] = []
        stats = {"total": len(reviews), "spam": 0, "duplicate": 0, "language": 0}

        for review in reviews:
            # Normalize text
            text = self._normalize_text(review.review_text)
            if not text:
                continue

            # Spam check
            if remove_spam and self._is_spam(text):
                stats["spam"] += 1
                continue

            # Deduplication
            if deduplicate and self._is_duplicate(text):
                stats["duplicate"] += 1
                continue

            # Language filter
            lang = self._detect_language(text)
            if lang not in allowed_languages:
                stats["language"] += 1
                continue

            # Keep the review with cleaned text
            cleaned_review = review.model_copy(update={"review_text": text})
            cleaned.append(cleaned_review)

        logger.info(
            f"Data cleaning: {stats['total']} → {len(cleaned)} reviews "
            f"(spam={stats['spam']}, dup={stats['duplicate']}, lang={stats['language']})"
        )
        return cleaned
