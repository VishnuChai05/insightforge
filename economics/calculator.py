"""
Project Prism — Unit Economics Calculator

Implements financial formulas from the TRD:
- Gross Margin = (MRP - COGS) / MRP
- Break-even ROAS = 1 / Contribution Margin
- Break-even Units = Fixed Costs / Contribution per Unit
- Working Capital = COGS × Initial Batch Volume
"""

import logging
from typing import Dict, Optional

from models import COGSBreakdown, ProductConcept, UnitEconomics

logger = logging.getLogger("Project Prism.economics.calculator")

# Default category benchmarks for Indian D2C wellness products
CATEGORY_BENCHMARKS = {
    "hair_loss": {
        "avg_mrp": 499.0,
        "ingredient_pct": 0.15,  # % of MRP
        "packaging_pct": 0.08,
        "manufacturing_pct": 0.07,
        "logistics_pct": 0.05,
        "platform_fees_pct": 0.15,
        "avg_cac_low": 150.0,
        "avg_cac_high": 350.0,
        "fixed_costs": 50000.0,
        "initial_batch": 500,
    },
    "acne": {
        "avg_mrp": 399.0,
        "ingredient_pct": 0.12,
        "packaging_pct": 0.08,
        "manufacturing_pct": 0.06,
        "logistics_pct": 0.05,
        "platform_fees_pct": 0.15,
        "avg_cac_low": 120.0,
        "avg_cac_high": 300.0,
        "fixed_costs": 40000.0,
        "initial_batch": 500,
    },
}

DEFAULT_BENCHMARK = {
    "avg_mrp": 449.0,
    "ingredient_pct": 0.14,
    "packaging_pct": 0.08,
    "manufacturing_pct": 0.07,
    "logistics_pct": 0.05,
    "platform_fees_pct": 0.15,
    "avg_cac_low": 130.0,
    "avg_cac_high": 320.0,
    "fixed_costs": 45000.0,
    "initial_batch": 500,
}


class UnitEconomicsCalculator:
    """
    Calculates complete unit economics for a product concept.
    """

    def _parse_mrp_from_price_band(self, price_band: str) -> Optional[float]:
        """Extract MRP from price band string like '₹399–₹599'."""
        import re
        nums = re.findall(r"\d+", price_band.replace(",", ""))
        if len(nums) >= 2:
            return (float(nums[0]) + float(nums[1])) / 2
        elif len(nums) == 1:
            return float(nums[0])
        return None

    def calculate_cogs(
        self, mrp: float, category: str
    ) -> COGSBreakdown:
        """Calculate COGS breakdown based on category benchmarks."""
        bench = CATEGORY_BENCHMARKS.get(category, DEFAULT_BENCHMARK)

        ingredient = mrp * bench["ingredient_pct"]
        packaging = mrp * bench["packaging_pct"]
        manufacturing = mrp * bench["manufacturing_pct"]
        logistics = mrp * bench["logistics_pct"]
        platform_fees = mrp * bench["platform_fees_pct"]
        total = ingredient + packaging + manufacturing + logistics + platform_fees

        return COGSBreakdown(
            ingredient_cost=round(ingredient, 2),
            packaging_cost=round(packaging, 2),
            manufacturing_cost=round(manufacturing, 2),
            logistics_cost=round(logistics, 2),
            platform_fees=round(platform_fees, 2),
            total_cogs=round(total, 2),
        )

    def calculate(
        self,
        concept: ProductConcept,
        mrp_override: Optional[float] = None,
    ) -> UnitEconomics:
        """
        Calculate complete unit economics for a product concept.

        Args:
            concept: The product concept.
            mrp_override: Optional MRP override (else inferred from price band).

        Returns:
            Full UnitEconomics breakdown.
        """
        category = concept.category or "default"
        bench = CATEGORY_BENCHMARKS.get(category, DEFAULT_BENCHMARK)

        # Determine MRP
        mrp = mrp_override
        if mrp is None:
            mrp = self._parse_mrp_from_price_band(concept.suggested_price_band)
        if mrp is None:
            mrp = bench["avg_mrp"]

        # COGS
        cogs = self.calculate_cogs(mrp, category)

        # Gross Margin
        gross_margin = (mrp - cogs.total_cogs) / mrp if mrp > 0 else 0

        # Contribution Margin (after platform fees are in COGS)
        contribution_per_unit = mrp - cogs.total_cogs
        contribution_margin = contribution_per_unit / mrp if mrp > 0 else 0

        # CAC estimates
        cac_low = bench["avg_cac_low"]
        cac_high = bench["avg_cac_high"]

        # Break-even ROAS
        breakeven_roas = 1 / contribution_margin if contribution_margin > 0 else float("inf")

        # Break-even Units
        fixed_costs = bench["fixed_costs"]
        breakeven_units = (
            int(fixed_costs / contribution_per_unit)
            if contribution_per_unit > 0
            else 0
        )

        # Working Capital & First Batch Capital
        initial_batch = bench["initial_batch"]
        working_capital = cogs.total_cogs * initial_batch
        first_batch_capital = working_capital + fixed_costs

        # Sensitivity Analysis (±15% CAC)
        from economics.sensitivity import SensitivityAnalyzer
        sensitivity = SensitivityAnalyzer().analyze(
            mrp=mrp,
            cogs=cogs.total_cogs,
            cac_base=(cac_low + cac_high) / 2,
        )

        economics = UnitEconomics(
            mrp=mrp,
            cogs=cogs,
            gross_margin=round(gross_margin, 4),
            contribution_margin=round(contribution_margin, 4),
            estimated_cac_low=cac_low,
            estimated_cac_high=cac_high,
            breakeven_roas=round(breakeven_roas, 2),
            breakeven_units=breakeven_units,
            first_batch_capital=round(first_batch_capital, 2),
            working_capital=round(working_capital, 2),
            sensitivity_analysis=sensitivity,
        )

        logger.info(
            f"Unit economics for '{concept.product_name}': "
            f"MRP=₹{mrp}, GM={gross_margin:.1%}, "
            f"BE-ROAS={breakeven_roas:.2f}, BE-Units={breakeven_units}"
        )

        return economics
