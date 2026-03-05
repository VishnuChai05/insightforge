"""
Project Prism — Signal Detector

Detects market signals from forum discussions including:
- Consumer pain points and complaints
- Emerging ingredient trends
- Technology innovations
- Unmet needs
- Competitor weaknesses
"""

import logging
import re
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Tuple

from models import (
    DataSource,
    ForumSignal,
    OpportunityAlert,
    OpportunityType,
    RedditPost,
    ReviewData,
    UrgencyLevel,
)

logger = logging.getLogger("Project Prism.radar.signal_detector")


# ══════════════════════════════════════════════════════════════════════════════
# SIGNAL DETECTION KEYWORDS
# ══════════════════════════════════════════════════════════════════════════════

# Pain point indicators - phrases that signal consumer dissatisfaction
PAIN_POINT_PATTERNS = [
    # Direct complaints
    r"\b(doesn'?t work|not working|stopped working|never worked)\b",
    r"\b(no results?|no effect|didn'?t help|didn'?t see any)\b",
    r"\b(waste of money|overpriced|too expensive|not worth)\b",
    r"\b(side effects?|reactions?|irritation|breakout|burning)\b",
    r"\b(disappointed|frustrat|hate|worst|terrible|horrible)\b",
    r"\b(looking for|searching for|need something|wish there was)\b",
    r"\b(nothing works|tried everything|can'?t find)\b",
    r"\b(why isn'?t there|why doesn'?t anyone make)\b",
    
    # Product issues
    r"\b(sticky|greasy|oily feel|leaves residue)\b",
    r"\b(smell bad|smells terrible|fragrance issue)\b",
    r"\b(doesn'?t absorb|takes too long|hard to use)\b",
    r"\b(packaging issue|leaked|broke|damaged)\b",
    
    # Specific wellness concerns
    r"\b(still losing hair|hair still falling|no regrowth)\b",
    r"\b(acne came back|breakouts again|pimples still)\b",
    r"\b(no energy|still tired|doesn'?t boost)\b",
    r"\b(sleep still|can'?t sleep|insomnia)\b",
]

# Ingredient trend indicators
INGREDIENT_TREND_PATTERNS = [
    r"\b(has anyone tried|anyone using|thoughts on|opinions on)\b.*\b(new|latest)\b",
    r"\b(new ingredient|new active|latest research|recent study)\b",
    r"\b(better than|more effective than|switched to|replaced with)\b",
    r"\b(trend|trending|popular now|everyone'?s using)\b",
    r"\b(discovered|found out about|just learned about)\b",
]

# Technology innovation indicators
TECH_INNOVATION_PATTERNS = [
    r"\b(new technology|innovation|breakthrough|revolutionary)\b",
    r"\b(liposomal|encapsulated|nano|micro-emulsion|bio-available)\b",
    r"\b(sustained release|slow release|time release|extended release)\b",
    r"\b(patented|proprietary|unique formula|first of its kind)\b",
    r"\b(clinical study|clinically proven|clinical trial|research shows)\b",
]

# Unmet need indicators
UNMET_NEED_PATTERNS = [
    r"\b(wish there was|if only there was|would love if)\b",
    r"\b(looking for something|searching for|can'?t find)\b",
    r"\b(why doesn'?t anyone|why isn'?t there|doesn'?t exist)\b",
    r"\b(need a product|need something that|want a product)\b",
    r"\b(combination of|all-in-one|multi-purpose|2-?in-?1|3-?in-?1)\b",
]

# Competitor weakness indicators
COMPETITOR_WEAKNESS_PATTERNS = [
    r"\b(brand name).*(doesn'?t work|overpriced|disappointed|switched from)\b",
    r"\b(switched from|stopped using|returned|refund)\b.*\b(brand)\b",
    r"\b(better alternative|cheaper option|looking to replace)\b",
    r"\b(fake reviews?|paid reviews?|not genuine)\b",
]

# Trending ingredients to watch
TRENDING_INGREDIENTS = {
    "haircare": [
        "rosemary oil", "redensyl", "procapil", "capixyl", "anagain",
        "peptides", "caffeine", "saw palmetto", "pumpkin seed oil",
        "rice water", "rosemary water", "batana oil", "marula oil",
    ],
    "skincare": [
        "bakuchiol", "tranexamic acid", "azelaic acid", "snail mucin",
        "centella asiatica", "cica", "mugwort", "propolis", "peptides",
        "pha", "polyglutamic acid", "squalane", "ceramides",
        "niacinamide", "vitamin c", "retinol", "alpha arbutin",
    ],
    "supplements": [
        "shilajit", "ashwagandha", "sea moss", "berberine", "turkesterone",
        "tongkat ali", "fadogia agrestis", "apigenin", "magnesium threonate",
        "l-theanine", "lion's mane", "cordyceps", "rhodiola", "ksm-66",
    ],
}


class SignalDetector:
    """
    Detects market opportunity signals from forum posts and reviews.
    """

    def __init__(self):
        self._compiled_patterns: Dict[OpportunityType, List[re.Pattern]] = {}
        self._compile_patterns()

    def _compile_patterns(self):
        """Pre-compile regex patterns for efficiency."""
        self._compiled_patterns = {
            OpportunityType.PAIN_POINT: [
                re.compile(p, re.IGNORECASE) for p in PAIN_POINT_PATTERNS
            ],
            OpportunityType.INGREDIENT_TREND: [
                re.compile(p, re.IGNORECASE) for p in INGREDIENT_TREND_PATTERNS
            ],
            OpportunityType.TECH_INNOVATION: [
                re.compile(p, re.IGNORECASE) for p in TECH_INNOVATION_PATTERNS
            ],
            OpportunityType.UNMET_NEED: [
                re.compile(p, re.IGNORECASE) for p in UNMET_NEED_PATTERNS
            ],
            OpportunityType.COMPETITOR_WEAKNESS: [
                re.compile(p, re.IGNORECASE) for p in COMPETITOR_WEAKNESS_PATTERNS
            ],
        }

    def detect_signal_type(self, text: str) -> List[Tuple[OpportunityType, List[str]]]:
        """
        Detect what types of signals are present in text.
        Returns list of (signal_type, matched_keywords).
        """
        results = []
        
        for signal_type, patterns in self._compiled_patterns.items():
            matched_keywords = []
            for pattern in patterns:
                matches = pattern.findall(text)
                if matches:
                    matched_keywords.extend(
                        [m if isinstance(m, str) else m[0] for m in matches]
                    )
            
            if matched_keywords:
                results.append((signal_type, list(set(matched_keywords))))
        
        return results

    def detect_trending_ingredients(self, text: str) -> List[str]:
        """Detect mentions of trending ingredients in text."""
        text_lower = text.lower()
        found = []
        
        for category, ingredients in TRENDING_INGREDIENTS.items():
            for ingredient in ingredients:
                if ingredient.lower() in text_lower:
                    found.append(ingredient)
        
        return found

    def calculate_sentiment_score(self, text: str) -> float:
        """
        Quick sentiment estimation based on keyword presence.
        Returns -1 (very negative) to 1 (very positive).
        """
        text_lower = text.lower()
        
        negative_words = [
            "hate", "terrible", "awful", "worst", "horrible", "disappointed",
            "waste", "scam", "fake", "doesn't work", "no results", "useless",
            "regret", "angry", "frustrated", "annoyed", "irritated", "failed",
        ]
        positive_words = [
            "love", "amazing", "excellent", "best", "perfect", "wonderful",
            "great", "fantastic", "works", "effective", "recommend", "helped",
            "improved", "happy", "satisfied", "impressed", "miracle", "holy grail",
        ]
        
        neg_count = sum(1 for w in negative_words if w in text_lower)
        pos_count = sum(1 for w in positive_words if w in text_lower)
        
        total = neg_count + pos_count
        if total == 0:
            return 0.0
        
        return (pos_count - neg_count) / total

    def extract_signals_from_posts(
        self,
        posts,
        source: DataSource = DataSource.REDDIT,
    ) -> List[ForumSignal]:
        """Extract signals from Reddit posts (accepts RedditPost objects or dicts)."""
        signals = []
        
        for post in posts:
            # Handle both RedditPost objects and dicts
            if isinstance(post, dict):
                title = post.get("title", "") or ""
                body = post.get("selftext", "") or post.get("body", "") or ""
                url = post.get("permalink", "") or post.get("url", "")
                if url and not url.startswith("http"):
                    url = f"https://reddit.com{url}"
                author = post.get("author", "")
                score = post.get("score", 0) or 0
                created_utc = post.get("created_utc", 0)
                created_at = datetime.fromtimestamp(created_utc) if created_utc else None
            else:
                title = getattr(post, "title", "") or ""
                body = getattr(post, "body", "") or ""
                url = getattr(post, "url", "")
                author = getattr(post, "author", "")
                score = getattr(post, "score", 0)
                created_at = getattr(post, "created_at", None)
            
            text = f"{title} {body}".strip()
            if len(text) < 20:
                continue
            
            # Detect signal types
            signal_types = self.detect_signal_type(text)
            trending_ingredients = self.detect_trending_ingredients(text)
            
            # If ingredient trend detected, add that signal type
            if trending_ingredients and not any(
                st[0] == OpportunityType.INGREDIENT_TREND for st in signal_types
            ):
                signal_types.append((OpportunityType.INGREDIENT_TREND, trending_ingredients))
            
            # Create signals for each detected type
            for signal_type, keywords in signal_types:
                signals.append(
                    ForumSignal(
                        source=source,
                        text=text[:500],  # Truncate for storage
                        url=url,
                        author=author,
                        score=score,
                        created_at=created_at,
                        signal_type=signal_type,
                        keywords_matched=keywords,
                        sentiment_score=self.calculate_sentiment_score(text),
                    )
                )
        
        return signals

    def extract_signals_from_reviews(
        self,
        reviews: List[ReviewData],
    ) -> List[ForumSignal]:
        """Extract signals from e-commerce reviews."""
        signals = []
        
        for review in reviews:
            text = review.review_text.strip()
            if len(text) < 20:
                continue
            
            signal_types = self.detect_signal_type(text)
            trending_ingredients = self.detect_trending_ingredients(text)
            
            if trending_ingredients:
                signal_types.append((OpportunityType.INGREDIENT_TREND, trending_ingredients))
            
            for signal_type, keywords in signal_types:
                signals.append(
                    ForumSignal(
                        source=review.source,
                        text=text[:500],
                        url=review.url,
                        signal_type=signal_type,
                        keywords_matched=keywords,
                        sentiment_score=self.calculate_sentiment_score(text),
                    )
                )
        
        return signals

    def cluster_signals(
        self,
        signals: List[ForumSignal],
        min_signals: int = 3,
        min_cluster_size: int = None,  # Alias for min_signals
    ) -> List[OpportunityAlert]:
        # Handle parameter alias
        if min_cluster_size is not None:
            min_signals = min_cluster_size
        """
        Cluster related signals into opportunity alerts.
        Groups by signal type and common keywords.
        """
        # Group signals by type
        by_type: Dict[OpportunityType, List[ForumSignal]] = defaultdict(list)
        for signal in signals:
            by_type[signal.signal_type].append(signal)
        
        alerts = []
        
        for signal_type, type_signals in by_type.items():
            if len(type_signals) < min_signals:
                continue
            
            # Extract all keywords
            all_keywords: Dict[str, int] = defaultdict(int)
            for signal in type_signals:
                for kw in signal.keywords_matched:
                    all_keywords[kw.lower()] += 1
            
            # Find top keywords
            top_keywords = sorted(
                all_keywords.items(), key=lambda x: x[1], reverse=True
            )[:10]
            
            # Calculate metrics
            avg_sentiment = sum(s.sentiment_score for s in type_signals) / len(type_signals)
            avg_engagement = sum(s.score for s in type_signals) / len(type_signals)
            sources = list(set(s.source for s in type_signals))
            
            # Determine urgency based on signal count and velocity
            if len(type_signals) >= 20:
                urgency = UrgencyLevel.CRITICAL
            elif len(type_signals) >= 10:
                urgency = UrgencyLevel.HIGH
            elif len(type_signals) >= 5:
                urgency = UrgencyLevel.MEDIUM
            else:
                urgency = UrgencyLevel.LOW
            
            # Generate title based on type and keywords
            title = self._generate_alert_title(signal_type, top_keywords)
            
            # Extract representative quotes
            quotes = [
                s.text for s in sorted(
                    type_signals, key=lambda x: x.score, reverse=True
                )[:5]
            ]
            
            alert = OpportunityAlert(
                id=f"{signal_type.value}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                title=title,
                opportunity_type=signal_type,
                urgency=urgency,
                signal_count=len(type_signals),
                sources=sources,
                pain_point=self._extract_pain_point(signal_type, quotes),
                consumer_quotes=quotes,
                keywords=[kw for kw, _ in top_keywords],
                sentiment_score=avg_sentiment,
                engagement_score=avg_engagement,
            )
            
            alerts.append(alert)
        
        return alerts

    def _generate_alert_title(
        self,
        signal_type: OpportunityType,
        keywords: List[Tuple[str, int]],
    ) -> str:
        """Generate a descriptive title for an alert."""
        top_kw = keywords[0][0] if keywords else "general"
        
        titles = {
            OpportunityType.PAIN_POINT: f"Consumer Pain Point: {top_kw}",
            OpportunityType.INGREDIENT_TREND: f"Trending Ingredient: {top_kw}",
            OpportunityType.TECH_INNOVATION: f"Technology Innovation: {top_kw}",
            OpportunityType.UNMET_NEED: f"Unmet Market Need: {top_kw}",
            OpportunityType.COMPETITOR_WEAKNESS: f"Competitor Gap: {top_kw}",
            OpportunityType.EMERGING_CATEGORY: f"Emerging Category: {top_kw}",
        }
        
        return titles.get(signal_type, f"Market Signal: {top_kw}")

    def _extract_pain_point(
        self,
        signal_type: OpportunityType,
        quotes: List[str],
    ) -> str:
        """Extract the core pain point from consumer quotes."""
        if not quotes:
            return ""
        
        # Use the most engaging quote as the pain point summary
        return quotes[0][:200] if quotes[0] else ""
