"""
Project Prism — Competition Density Analysis

Measures competition density: SKU count + keyword saturation + review distribution.
"""

import logging
from typing import Dict, List

from models import CompetitionDensity, ReviewData

logger = logging.getLogger("Project Prism.analysis.competition")


class CompetitionAnalyzer:
    """
    Analyzes competition density for a product category.

    Competition Density = f(SKU count, keyword saturation, review distribution)
    """

    def analyze(
        self,
        category: str,
        reviews: List[ReviewData],
        trend_keywords: List[str] = None,
    ) -> CompetitionDensity:
        """
        Calculate competition density for a category.

        Uses scraped review data to estimate SKU count,
        keyword saturation, and review distribution.
        """
        # SKU count — unique product names in reviews
        product_names = set()
        for r in reviews:
            if r.product_name and r.product_name != "Unknown":
                product_names.add(r.product_name.lower().strip())
        sku_count = len(product_names)

        # Keyword saturation — how many unique keywords are covered
        keyword_saturation = 0.0
        if trend_keywords:
            covered = 0
            for kw in trend_keywords:
                kw_lower = kw.lower()
                for name in product_names:
                    if kw_lower in name:
                        covered += 1
                        break
            keyword_saturation = covered / len(trend_keywords) if trend_keywords else 0

        # Review distribution score — Gini-like measure
        # High concentration = few products dominate = high competition
        review_counts: Dict[str, int] = {}
        for r in reviews:
            name = r.product_name.lower().strip() if r.product_name else "unknown"
            review_counts[name] = review_counts.get(name, 0) + 1

        review_dist_score = 0.0
        if review_counts:
            counts = sorted(review_counts.values(), reverse=True)
            total = sum(counts)
            if total > 0:
                # Top 20% products' review share
                top_20 = counts[: max(1, len(counts) // 5)]
                top_share = sum(top_20) / total
                review_dist_score = top_share  # Higher = more concentrated

        # Composite density score (normalized 0–1)
        # Weight: SKU = 40%, keyword = 30%, review dist = 30%
        import math
        normalized_sku = min(1.0, math.log1p(sku_count) / math.log1p(100))
        density_score = (
            0.4 * normalized_sku
            + 0.3 * keyword_saturation
            + 0.3 * review_dist_score
        )

        result = CompetitionDensity(
            category=category,
            sku_count=sku_count,
            keyword_saturation=round(keyword_saturation, 4),
            review_distribution_score=round(review_dist_score, 4),
            density_score=round(density_score, 4),
        )

        logger.info(
            f"Competition density for '{category}': "
            f"SKUs={sku_count}, kw_sat={keyword_saturation:.2f}, "
            f"review_dist={review_dist_score:.2f}, density={density_score:.4f}"
        )
        return result
