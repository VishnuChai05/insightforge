"""
Project Prism — Supplier Data Aggregator

Aggregates supplier data from multiple sources into unified MaterialIntelligence.
"""

import logging
from collections import defaultdict
from typing import Dict, List

from models import MaterialIntelligence, SupplierData

logger = logging.getLogger("Project Prism.sourcing.aggregator")


class SupplierAggregator:
    """Aggregates supplier data across IndiaMart, TradeIndia, and Alibaba."""

    def aggregate(self, suppliers: List[SupplierData]) -> List[MaterialIntelligence]:
        """
        Aggregate supplier data by material name.

        Returns:
            List of MaterialIntelligence with aggregated metrics.
        """
        # Group by material
        by_material: Dict[str, List[SupplierData]] = defaultdict(list)
        for s in suppliers:
            by_material[s.material_name.lower().strip()].append(s)

        results: List[MaterialIntelligence] = []
        for material_name, material_suppliers in by_material.items():
            # Price aggregation
            prices = [
                s.price_per_kg for s in material_suppliers
                if s.price_per_kg and s.price_per_kg > 0
            ]
            avg_price = sum(prices) / len(prices) if prices else None
            price_range = (
                f"₹{min(prices):.0f} – ₹{max(prices):.0f}/kg"
                if prices
                else "N/A"
            )

            # Certifications
            all_certs = set()
            for s in material_suppliers:
                all_certs.update(s.certifications)

            # Domestic vs import
            domestic_count = sum(1 for s in material_suppliers if s.is_domestic)
            import_count = len(material_suppliers) - domestic_count
            recommendation = "domestic" if domestic_count >= import_count else "import"

            # Top suppliers (sorted by price ascending)
            sorted_suppliers = sorted(
                material_suppliers,
                key=lambda s: s.price_per_kg if s.price_per_kg else float("inf"),
            )

            results.append(
                MaterialIntelligence(
                    material_name=material_name,
                    avg_price_per_kg=round(avg_price, 2) if avg_price else None,
                    price_range=price_range,
                    supplier_count=len(material_suppliers),
                    top_suppliers=sorted_suppliers[:5],
                    domestic_vs_import=recommendation,
                    certifications_available=list(all_certs),
                )
            )

        logger.info(f"Aggregated suppliers for {len(results)} materials")
        return results
