"""
Project Prism — Availability Scoring

Computes Availability Score (0–100) based on supplier count,
certifications, and MOQ flexibility.
"""

import logging
from typing import List

from models import MaterialIntelligence, SupplierData

logger = logging.getLogger("Project Prism.sourcing.scoring")


class AvailabilityScorer:
    """Scores raw material availability on a 0–100 scale."""

    def score(self, material: MaterialIntelligence) -> float:
        """
        Compute availability score for a material.

        Factors:
        - Supplier count (40%): more suppliers = more available
        - Certifications (30%): more certs = higher quality assurance
        - MOQ flexibility (20%): lower MOQ = easier for startups
        - Domestic availability (10%): domestic preferred for D2C

        Returns:
            Score from 0 to 100.
        """
        # Supplier count factor (0–40)
        supplier_score = min(40, material.supplier_count * 4)

        # Certifications factor (0–30)
        cert_count = len(material.certifications_available)
        cert_score = min(30, cert_count * 10)

        # MOQ flexibility factor (0–20)
        moq_score = 10  # Default mid-range
        if material.top_suppliers:
            low_moq_count = sum(
                1 for s in material.top_suppliers
                if s.moq and self._is_low_moq(s.moq)
            )
            moq_score = min(20, (low_moq_count / max(1, len(material.top_suppliers))) * 20)

        # Domestic availability (0–10)
        domestic_score = 10 if material.domestic_vs_import == "domestic" else 3

        total = supplier_score + cert_score + moq_score + domestic_score
        return round(min(100, total), 1)

    def _is_low_moq(self, moq_str: str) -> bool:
        """Check if MOQ is startup-friendly (< 100 kg or units)."""
        import re
        nums = re.findall(r"\d+", moq_str.replace(",", ""))
        if nums:
            return int(nums[0]) <= 100
        return True  # If can't parse, assume flexible

    def score_all(self, materials: List[MaterialIntelligence]) -> List[MaterialIntelligence]:
        """Score all materials and update their availability_score."""
        for mat in materials:
            mat.availability_score = self.score(mat)
            logger.debug(
                f"  {mat.material_name}: availability={mat.availability_score}/100"
            )
        logger.info(f"Scored availability for {len(materials)} materials")
        return materials
