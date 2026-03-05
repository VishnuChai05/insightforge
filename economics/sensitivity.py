"""
Project Prism — Sensitivity Analysis

±15% CAC sensitivity analysis as required by the PRD.
"""

import logging
from typing import Dict

logger = logging.getLogger("Project Prism.economics.sensitivity")


class SensitivityAnalyzer:
    """Performs CAC sensitivity analysis for unit economics."""

    def analyze(
        self,
        mrp: float,
        cogs: float,
        cac_base: float,
        variation: float = 0.15,
    ) -> Dict[str, float]:
        """
        Calculate sensitivity scenarios for CAC variation.

        Args:
            mrp: Maximum Retail Price.
            cogs: Total Cost of Goods Sold.
            cac_base: Base CAC estimate.
            variation: Variation percentage (default 15%).

        Returns:
            Dict with base, optimistic, pessimistic scenarios.
        """
        contribution = mrp - cogs
        if contribution <= 0:
            return {
                "base_cac": cac_base,
                "optimistic_cac": cac_base * (1 - variation),
                "pessimistic_cac": cac_base * (1 + variation),
                "base_roas": 0.0,
                "optimistic_roas": 0.0,
                "pessimistic_roas": 0.0,
                "base_profit_per_unit": 0.0,
                "optimistic_profit_per_unit": 0.0,
                "pessimistic_profit_per_unit": 0.0,
            }

        cac_optimistic = cac_base * (1 - variation)
        cac_pessimistic = cac_base * (1 + variation)

        contribution_margin = contribution / mrp

        return {
            "base_cac": round(cac_base, 2),
            "optimistic_cac": round(cac_optimistic, 2),
            "pessimistic_cac": round(cac_pessimistic, 2),
            "base_roas": round(1 / contribution_margin, 2) if contribution_margin > 0 else 0,
            "optimistic_roas": round(mrp / cac_optimistic, 2) if cac_optimistic > 0 else 0,
            "pessimistic_roas": round(mrp / cac_pessimistic, 2) if cac_pessimistic > 0 else 0,
            "base_profit_per_unit": round(contribution - cac_base, 2),
            "optimistic_profit_per_unit": round(contribution - cac_optimistic, 2),
            "pessimistic_profit_per_unit": round(contribution - cac_pessimistic, 2),
        }
