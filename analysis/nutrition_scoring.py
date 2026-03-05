"""
Project Prism — Nutrition Scoring Module

Implements NRF (Nutrient Rich Foods) scoring methodology for supplement
and nutrition product concepts. Based on NRF9.3 index methodology.

Reference: https://www.nutrientsreview.com/nrf
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger("Project Prism.analysis.nutrition_scoring")


class NutritionCategory(Enum):
    """Categories for nutrition scoring."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


@dataclass
class NutrientProfile:
    """Nutritional profile for a supplement concept."""
    # Nutrients to encourage (out of 100% DV per serving)
    protein_pct: float = 0.0
    fiber_pct: float = 0.0
    calcium_pct: float = 0.0
    iron_pct: float = 0.0
    potassium_pct: float = 0.0
    vitamin_a_pct: float = 0.0
    vitamin_c_pct: float = 0.0
    vitamin_d_pct: float = 0.0
    vitamin_e_pct: float = 0.0
    
    # Nutrients to limit (per serving)
    saturated_fat_g: float = 0.0
    sodium_mg: float = 0.0
    added_sugar_g: float = 0.0


@dataclass
class NutritionScore:
    """Complete nutrition scoring result."""
    nrf_score: float  # -100 to 100+ scale
    category: NutritionCategory
    encourage_score: float  # Sum of nutrients to encourage
    limit_score: float  # Sum of nutrients to limit
    strengths: List[str]
    improvements: List[str]
    market_positioning: str


# ═══════════════════════════════════════════════════════════════════════════════
# DAILY VALUE REFERENCES (Indian RDA where different)
# ═══════════════════════════════════════════════════════════════════════════════

DAILY_VALUES = {
    "protein": 50,  # grams
    "fiber": 25,  # grams
    "calcium": 1000,  # mg
    "iron": 18,  # mg (higher for women)
    "potassium": 3500,  # mg
    "vitamin_a": 900,  # mcg RAE
    "vitamin_c": 90,  # mg
    "vitamin_d": 20,  # mcg (800 IU)
    "vitamin_e": 15,  # mg
    "saturated_fat": 20,  # grams (limit)
    "sodium": 2300,  # mg (limit)
    "added_sugar": 50,  # grams (limit)
}

# ═══════════════════════════════════════════════════════════════════════════════
# SUPPLEMENT TYPE PROFILES (Typical nutrient profiles)
# ═══════════════════════════════════════════════════════════════════════════════

SUPPLEMENT_PROFILES: Dict[str, NutrientProfile] = {
    "whey_protein": NutrientProfile(
        protein_pct=50,  # High protein
        calcium_pct=15,
        iron_pct=5,
        vitamin_d_pct=10,
        sodium_mg=150,  # Some sodium
        added_sugar_g=2,
    ),
    "multivitamin": NutrientProfile(
        vitamin_a_pct=100,
        vitamin_c_pct=100,
        vitamin_d_pct=100,
        vitamin_e_pct=100,
        calcium_pct=25,
        iron_pct=100,
        potassium_pct=5,
    ),
    "probiotic": NutrientProfile(
        fiber_pct=10,  # Often includes prebiotic fiber
        calcium_pct=5,
    ),
    "omega3": NutrientProfile(
        vitamin_e_pct=15,  # Often added as antioxidant
    ),
    "collagen": NutrientProfile(
        protein_pct=35,
        vitamin_c_pct=50,  # Often added for absorption
    ),
    "greens_powder": NutrientProfile(
        fiber_pct=15,
        vitamin_a_pct=50,
        vitamin_c_pct=40,
        vitamin_e_pct=20,
        iron_pct=25,
        potassium_pct=10,
    ),
    "pre_workout": NutrientProfile(
        vitamin_c_pct=100,
        vitamin_e_pct=50,
        sodium_mg=300,  # Electrolytes
        added_sugar_g=5,
    ),
    "kids_vitamin": NutrientProfile(
        vitamin_a_pct=80,
        vitamin_c_pct=100,
        vitamin_d_pct=100,
        vitamin_e_pct=80,
        calcium_pct=15,
        iron_pct=50,
        added_sugar_g=3,  # Gummies have some sugar
    ),
    "womens_health": NutrientProfile(
        iron_pct=100,  # Important for women
        calcium_pct=30,
        vitamin_d_pct=100,
        vitamin_c_pct=100,
        fiber_pct=10,
    ),
    "hair_supplement": NutrientProfile(
        vitamin_a_pct=50,
        vitamin_c_pct=100,
        vitamin_e_pct=100,
        iron_pct=50,
        protein_pct=5,  # Biotin/amino acids
    ),
}


class NutritionScorer:
    """
    Calculates nutrition scores for supplement concepts using NRF methodology.
    
    NRF9.3 = (Sum of 9 nutrients to encourage) - (Sum of 3 nutrients to limit)
    Scaled to reference intake values.
    """

    def __init__(self):
        self.daily_values = DAILY_VALUES
        self.supplement_profiles = SUPPLEMENT_PROFILES

    def calculate_nrf_score(self, profile: NutrientProfile) -> NutritionScore:
        """
        Calculate NRF9.3-style score for a nutrient profile.
        
        Returns a score where higher is better.
        """
        # Sum nutrients to encourage (% of DV, capped at 100%)
        encourage_values = [
            min(profile.protein_pct, 100),
            min(profile.fiber_pct, 100),
            min(profile.calcium_pct, 100),
            min(profile.iron_pct, 100),
            min(profile.potassium_pct, 100),
            min(profile.vitamin_a_pct, 100),
            min(profile.vitamin_c_pct, 100),
            min(profile.vitamin_d_pct, 100),
            min(profile.vitamin_e_pct, 100),
        ]
        encourage_score = sum(encourage_values) / 9  # Average % of 9 nutrients
        
        # Calculate nutrients to limit (% of max allowed)
        sat_fat_pct = (profile.saturated_fat_g / self.daily_values["saturated_fat"]) * 100
        sodium_pct = (profile.sodium_mg / self.daily_values["sodium"]) * 100
        sugar_pct = (profile.added_sugar_g / self.daily_values["added_sugar"]) * 100
        
        limit_values = [sat_fat_pct, sodium_pct, sugar_pct]
        limit_score = sum(limit_values) / 3  # Average % of 3 nutrients to limit
        
        # NRF score = encourage - limit
        nrf_score = encourage_score - limit_score
        
        # Categorize
        if nrf_score >= 50:
            category = NutritionCategory.EXCELLENT
        elif nrf_score >= 25:
            category = NutritionCategory.GOOD
        elif nrf_score >= 0:
            category = NutritionCategory.FAIR
        else:
            category = NutritionCategory.POOR
        
        # Identify strengths and improvements
        strengths = []
        improvements = []
        
        nutrient_names = [
            "Protein", "Fiber", "Calcium", "Iron", "Potassium",
            "Vitamin A", "Vitamin C", "Vitamin D", "Vitamin E"
        ]
        
        for i, value in enumerate(encourage_values):
            if value >= 50:
                strengths.append(f"High {nutrient_names[i]} ({value:.0f}% DV)")
            elif value < 10:
                improvements.append(f"Consider adding {nutrient_names[i]}")
        
        if profile.added_sugar_g > 5:
            improvements.append("Reduce added sugar for cleaner label")
        if profile.sodium_mg > 200:
            improvements.append("Consider lower sodium formulation")
        
        # Market positioning
        if category == NutritionCategory.EXCELLENT:
            positioning = "Premium clean-label supplement with superior nutrient density"
        elif category == NutritionCategory.GOOD:
            positioning = "Well-balanced supplement suitable for daily use"
        elif category == NutritionCategory.FAIR:
            positioning = "Basic supplement - consider enhancing nutritional profile"
        else:
            positioning = "Needs reformulation - high in nutrients to limit"
        
        return NutritionScore(
            nrf_score=round(nrf_score, 1),
            category=category,
            encourage_score=round(encourage_score, 1),
            limit_score=round(limit_score, 1),
            strengths=strengths[:5],
            improvements=improvements[:3],
            market_positioning=positioning
        )

    def score_supplement_type(self, supplement_type: str) -> NutritionScore:
        """Get nutrition score for a known supplement type."""
        profile = self.supplement_profiles.get(
            supplement_type.lower().replace(" ", "_"),
            NutrientProfile()  # Empty profile if not found
        )
        return self.calculate_nrf_score(profile)

    def suggest_improvements(self, current_score: NutritionScore) -> List[str]:
        """Suggest specific improvements to boost nutrition score."""
        suggestions = []
        
        if current_score.nrf_score < 50:
            suggestions.append("Add Vitamin D3 (widespread deficiency in India)")
            suggestions.append("Consider adding Zinc for immunity benefits")
        
        if current_score.limit_score > 10:
            suggestions.append("Use natural sweeteners (stevia) instead of sugar")
            suggestions.append("Reduce sodium by using potassium-based alternatives")
        
        if current_score.encourage_score < 40:
            suggestions.append("Add prebiotic fiber for gut health angle")
            suggestions.append("Include Vitamin C for absorption and immunity")
        
        return suggestions[:4]

    def compare_to_competitors(self, score: NutritionScore, category: str) -> Dict[str, Any]:
        """Compare nutrition score to typical category competitors."""
        # Typical competitor scores by category
        competitor_benchmarks = {
            "mm_nutrition": {"avg_score": 35, "leader_score": 55},
            "bw_health": {"avg_score": 40, "leader_score": 60},
            "lj_kids": {"avg_score": 30, "leader_score": 50},
        }
        
        benchmark = competitor_benchmarks.get(category, {"avg_score": 35, "leader_score": 50})
        
        return {
            "your_score": score.nrf_score,
            "category_average": benchmark["avg_score"],
            "category_leader": benchmark["leader_score"],
            "vs_average": f"{'+' if score.nrf_score > benchmark['avg_score'] else ''}{score.nrf_score - benchmark['avg_score']:.0f} points",
            "vs_leader": f"{'+' if score.nrf_score > benchmark['leader_score'] else ''}{score.nrf_score - benchmark['leader_score']:.0f} points",
            "competitive_position": "Leader" if score.nrf_score >= benchmark["leader_score"] else "Above Average" if score.nrf_score > benchmark["avg_score"] else "Below Average"
        }

    def get_category_recommendations(self, category: str) -> Dict[str, Any]:
        """Get nutrition recommendations for a product category."""
        recommendations = {
            "mm_nutrition": {
                "focus_nutrients": ["Protein", "Creatine", "Vitamin D", "Zinc"],
                "avoid": ["Excessive sugar", "Artificial sweeteners controversy"],
                "trending": ["Clean label", "Plant-based options", "Transparency"],
                "target_nrf": 45,
            },
            "mm_hair": {
                "focus_nutrients": ["Biotin", "Iron", "Vitamin E", "Zinc"],
                "avoid": ["High sodium", "Artificial colors"],
                "trending": ["Ayurvedic ingredients", "Collagen peptides"],
                "target_nrf": 35,
            },
            "bw_health": {
                "focus_nutrients": ["Iron", "Calcium", "Vitamin D", "Folate"],
                "avoid": ["High sugar", "Non-vegan ingredients"],
                "trending": ["Hormone balance", "Gut health", "Skin-from-within"],
                "target_nrf": 50,
            },
            "lj_kids": {
                "focus_nutrients": ["Vitamin D", "Calcium", "Iron", "DHA"],
                "avoid": ["Artificial colors", "High sugar", "Allergens"],
                "trending": ["Gummy format", "Natural flavors", "No artificial"],
                "target_nrf": 40,
            },
        }
        
        return recommendations.get(category, recommendations["mm_nutrition"])


# Singleton instance
_nutrition_scorer: Optional[NutritionScorer] = None


def get_nutrition_scorer() -> NutritionScorer:
    """Get singleton nutrition scorer instance."""
    global _nutrition_scorer
    if _nutrition_scorer is None:
        _nutrition_scorer = NutritionScorer()
    return _nutrition_scorer
