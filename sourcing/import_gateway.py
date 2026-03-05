"""
Project Prism — Import Gateway Recommender

Recommends import ports (Mundra, Nhava Sheva, Chennai) based on
supplier country and material type.
"""

import logging
from typing import Dict, List, Optional

from models import MaterialIntelligence

logger = logging.getLogger("Project Prism.sourcing.import_gateway")

# Indian port mapping by supplier country/region
PORT_RECOMMENDATIONS: Dict[str, str] = {
    "china": "Nhava Sheva (Mumbai) or Mundra Port (Gujarat)",
    "usa": "Nhava Sheva (Mumbai)",
    "germany": "Nhava Sheva (Mumbai)",
    "france": "Nhava Sheva (Mumbai)",
    "japan": "Chennai Port",
    "south korea": "Chennai Port",
    "taiwan": "Chennai Port",
    "thailand": "Chennai Port",
    "malaysia": "Chennai Port or Mundra Port",
    "indonesia": "Chennai Port",
    "vietnam": "Chennai Port",
    "nepal": "Land border — Birgunj / Raxaul",
    "bangladesh": "Land border — Petrapole / Benapole",
}

DEFAULT_PORT = "Mundra Port (Gujarat) — largest commercial port"


class ImportGatewayRecommender:
    """Recommends import ports based on supplier geography."""

    def recommend(self, material: MaterialIntelligence) -> Optional[str]:
        """
        Recommend import gateway for a material.

        Returns None if material is domestically sourced.
        """
        if material.domestic_vs_import == "domestic":
            return None

        # Check supplier countries
        countries = set()
        for supplier in material.top_suppliers:
            if supplier.country:
                countries.add(supplier.country.lower().strip())

        recommendations = []
        for country in countries:
            port = PORT_RECOMMENDATIONS.get(country, DEFAULT_PORT)
            recommendations.append(f"{country.title()}: {port}")

        if recommendations:
            return "; ".join(recommendations)
        return DEFAULT_PORT

    def recommend_all(
        self, materials: List[MaterialIntelligence]
    ) -> List[MaterialIntelligence]:
        """Add port recommendations to all materials."""
        for mat in materials:
            port = self.recommend(mat)
            mat.recommended_port = port
            if port:
                logger.debug(f"  {mat.material_name}: port={port}")
        return materials
