"""
Project Prism — COGS Model

Detailed COGS breakdown: ingredient + packaging + manufacturing + logistics + platform fees.
"""

import logging
from typing import Dict, List, Optional

from models import COGSBreakdown, MaterialIntelligence

logger = logging.getLogger("Project Prism.economics.cogs_model")


class COGSModel:
    """
    Builds a detailed COGS model using real supplier data when available.
    Falls back to category benchmarks otherwise.
    """

    # Default costs per unit for packaging tiers (INR)
    PACKAGING_TIERS = {
        "basic": 15.0,     # Simple tube/sachet
        "standard": 35.0,  # Bottle with cap
        "premium": 65.0,   # Glass bottle / dropper / pump
    }

    # Manufacturing cost per unit tiers (INR)
    MANUFACTURING_TIERS = {
        "simple": 20.0,    # Basic mixing
        "moderate": 40.0,  # Emulsion / gel
        "complex": 70.0,   # Multi-phase / encapsulation
    }

    def estimate_from_suppliers(
        self,
        materials: List[MaterialIntelligence],
        batch_size: int = 500,
        format_type: str = "standard",
        complexity: str = "moderate",
        logistics_per_unit: float = 25.0,
        platform_fee_pct: float = 0.15,
        mrp: float = 449.0,
    ) -> COGSBreakdown:
        """
        Build COGS from actual supplier data.

        Args:
            materials: List of materials with pricing info.
            batch_size: Production batch size.
            format_type: Packaging tier (basic/standard/premium).
            complexity: Manufacturing complexity (simple/moderate/complex).
            logistics_per_unit: Logistics cost per unit.
            platform_fee_pct: Platform fee as percentage of MRP.
            mrp: MRP for platform fee calculation.

        Returns:
            Detailed COGSBreakdown.
        """
        # Ingredient cost (sum of all materials per unit)
        ingredient_cost = 0.0
        for mat in materials:
            if mat.avg_price_per_kg:
                # Assume ~50g of each ingredient per unit
                cost_per_unit = (mat.avg_price_per_kg / 1000) * 50
                ingredient_cost += cost_per_unit

        # Fallback if no supplier data
        if ingredient_cost == 0:
            ingredient_cost = mrp * 0.14

        packaging = self.PACKAGING_TIERS.get(format_type, 35.0)
        manufacturing = self.MANUFACTURING_TIERS.get(complexity, 40.0)
        platform_fees = mrp * platform_fee_pct
        total = ingredient_cost + packaging + manufacturing + logistics_per_unit + platform_fees

        return COGSBreakdown(
            ingredient_cost=round(ingredient_cost, 2),
            packaging_cost=round(packaging, 2),
            manufacturing_cost=round(manufacturing, 2),
            logistics_cost=round(logistics_per_unit, 2),
            platform_fees=round(platform_fees, 2),
            total_cogs=round(total, 2),
        )
