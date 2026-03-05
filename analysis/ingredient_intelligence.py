"""
Project Prism — Ingredient Intelligence Module

Provides ingredient lookup, formulation validation, and competitive analysis
for skincare, haircare, and supplement products.
"""

import logging
from typing import List, Dict, Optional, Any
from dataclasses import dataclass

logger = logging.getLogger("Project Prism.analysis.ingredient_intelligence")


@dataclass
class IngredientInfo:
    """Information about a cosmetic/supplement ingredient."""
    name: str
    category: str  # active, carrier, preservative, fragrance, etc.
    benefits: List[str]
    concerns: List[str]
    common_products: List[str]
    efficacy_rating: float  # 1-5 scale
    cost_tier: str  # low, medium, high, premium


# ═══════════════════════════════════════════════════════════════════════════════
# SKINCARE & HAIRCARE INGREDIENT DATABASE
# ═══════════════════════════════════════════════════════════════════════════════

SKINCARE_INGREDIENTS: Dict[str, IngredientInfo] = {
    # Actives - High Efficacy
    "retinol": IngredientInfo(
        name="Retinol (Vitamin A)",
        category="active",
        benefits=["anti-aging", "cell turnover", "acne treatment", "collagen boost"],
        concerns=["photosensitivity", "irritation", "not pregnancy-safe"],
        common_products=["serums", "night creams", "treatments"],
        efficacy_rating=4.8,
        cost_tier="medium"
    ),
    "niacinamide": IngredientInfo(
        name="Niacinamide (Vitamin B3)",
        category="active",
        benefits=["pore minimizing", "oil control", "brightening", "barrier repair"],
        concerns=["flushing at high concentrations"],
        common_products=["serums", "moisturizers", "toners"],
        efficacy_rating=4.5,
        cost_tier="low"
    ),
    "vitamin c": IngredientInfo(
        name="Vitamin C (L-Ascorbic Acid)",
        category="active",
        benefits=["brightening", "antioxidant", "collagen synthesis", "hyperpigmentation"],
        concerns=["oxidation", "pH sensitivity", "can irritate sensitive skin"],
        common_products=["serums", "moisturizers"],
        efficacy_rating=4.7,
        cost_tier="medium"
    ),
    "salicylic acid": IngredientInfo(
        name="Salicylic Acid (BHA)",
        category="active",
        benefits=["acne treatment", "exfoliation", "pore cleansing", "anti-inflammatory"],
        concerns=["drying", "not pregnancy-safe"],
        common_products=["cleansers", "toners", "spot treatments"],
        efficacy_rating=4.6,
        cost_tier="low"
    ),
    "hyaluronic acid": IngredientInfo(
        name="Hyaluronic Acid",
        category="active",
        benefits=["hydration", "plumping", "moisture retention"],
        concerns=["can draw moisture from skin in dry climates"],
        common_products=["serums", "moisturizers", "masks"],
        efficacy_rating=4.4,
        cost_tier="low"
    ),
    "alpha arbutin": IngredientInfo(
        name="Alpha Arbutin",
        category="active",
        benefits=["brightening", "hyperpigmentation", "safe alternative to hydroquinone"],
        concerns=["slower results than hydroquinone"],
        common_products=["serums", "treatments"],
        efficacy_rating=4.2,
        cost_tier="medium"
    ),
    "glycolic acid": IngredientInfo(
        name="Glycolic Acid (AHA)",
        category="active",
        benefits=["exfoliation", "brightening", "texture improvement", "anti-aging"],
        concerns=["sun sensitivity", "irritation", "not for sensitive skin"],
        common_products=["toners", "peels", "serums"],
        efficacy_rating=4.5,
        cost_tier="low"
    ),
    "azelaic acid": IngredientInfo(
        name="Azelaic Acid",
        category="active",
        benefits=["acne", "rosacea", "hyperpigmentation", "anti-inflammatory"],
        concerns=["mild stinging initially"],
        common_products=["serums", "creams"],
        efficacy_rating=4.3,
        cost_tier="medium"
    ),
    "ceramides": IngredientInfo(
        name="Ceramides",
        category="active",
        benefits=["barrier repair", "moisture retention", "eczema relief"],
        concerns=["none significant"],
        common_products=["moisturizers", "cleansers"],
        efficacy_rating=4.4,
        cost_tier="medium"
    ),
    "peptides": IngredientInfo(
        name="Peptides",
        category="active",
        benefits=["anti-aging", "collagen stimulation", "firming"],
        concerns=["stability issues", "variable efficacy"],
        common_products=["serums", "eye creams"],
        efficacy_rating=4.0,
        cost_tier="high"
    ),
}

HAIRCARE_INGREDIENTS: Dict[str, IngredientInfo] = {
    "minoxidil": IngredientInfo(
        name="Minoxidil",
        category="active",
        benefits=["hair regrowth", "FDA approved", "clinically proven"],
        concerns=["initial shedding", "scalp irritation", "must use continuously"],
        common_products=["serums", "foams", "solutions"],
        efficacy_rating=4.8,
        cost_tier="medium"
    ),
    "finasteride": IngredientInfo(
        name="Finasteride",
        category="active",
        benefits=["DHT blocker", "stops hair loss", "clinically proven"],
        concerns=["prescription only", "sexual side effects", "not for women"],
        common_products=["tablets", "topical solutions"],
        efficacy_rating=4.9,
        cost_tier="medium"
    ),
    "biotin": IngredientInfo(
        name="Biotin (Vitamin B7)",
        category="active",
        benefits=["hair strength", "nail health", "general wellness"],
        concerns=["limited evidence for hair growth", "can affect lab tests"],
        common_products=["supplements", "shampoos", "serums"],
        efficacy_rating=3.5,
        cost_tier="low"
    ),
    "caffeine": IngredientInfo(
        name="Caffeine",
        category="active",
        benefits=["stimulates hair follicles", "DHT blocking", "scalp circulation"],
        concerns=["mild compared to minoxidil"],
        common_products=["shampoos", "serums", "tonics"],
        efficacy_rating=3.8,
        cost_tier="low"
    ),
    "ketoconazole": IngredientInfo(
        name="Ketoconazole",
        category="active",
        benefits=["anti-dandruff", "anti-fungal", "may reduce DHT locally"],
        concerns=["prescription strength more effective"],
        common_products=["shampoos"],
        efficacy_rating=4.2,
        cost_tier="low"
    ),
    "saw palmetto": IngredientInfo(
        name="Saw Palmetto",
        category="active",
        benefits=["natural DHT blocker", "prostate health"],
        concerns=["weaker than finasteride", "variable quality"],
        common_products=["supplements", "serums"],
        efficacy_rating=3.2,
        cost_tier="low"
    ),
    "redensyl": IngredientInfo(
        name="Redensyl",
        category="active",
        benefits=["hair growth stimulation", "stem cell activation"],
        concerns=["newer ingredient", "less clinical data"],
        common_products=["serums", "tonics"],
        efficacy_rating=3.8,
        cost_tier="high"
    ),
    "onion extract": IngredientInfo(
        name="Onion Extract",
        category="active",
        benefits=["sulfur content", "scalp health", "popular in India"],
        concerns=["smell", "limited clinical evidence"],
        common_products=["oils", "shampoos"],
        efficacy_rating=3.0,
        cost_tier="low"
    ),
    "bhringraj": IngredientInfo(
        name="Bhringraj (Eclipta Alba)",
        category="active",
        benefits=["ayurvedic hair tonic", "scalp nourishment", "traditional remedy"],
        concerns=["limited clinical studies"],
        common_products=["oils", "shampoos"],
        efficacy_rating=3.0,
        cost_tier="low"
    ),
}

SUPPLEMENT_INGREDIENTS: Dict[str, IngredientInfo] = {
    "whey protein": IngredientInfo(
        name="Whey Protein Isolate/Concentrate",
        category="protein",
        benefits=["muscle building", "high bioavailability", "complete amino acids"],
        concerns=["lactose issues", "digestive discomfort for some"],
        common_products=["protein powders", "bars"],
        efficacy_rating=4.8,
        cost_tier="medium"
    ),
    "creatine": IngredientInfo(
        name="Creatine Monohydrate",
        category="performance",
        benefits=["muscle strength", "power output", "well-researched"],
        concerns=["water retention", "not for kidney issues"],
        common_products=["powders", "capsules"],
        efficacy_rating=4.9,
        cost_tier="low"
    ),
    "ashwagandha": IngredientInfo(
        name="Ashwagandha (KSM-66)",
        category="adaptogen",
        benefits=["stress reduction", "testosterone support", "sleep quality"],
        concerns=["thyroid interactions", "pregnancy unsafe"],
        common_products=["capsules", "powders", "gummies"],
        efficacy_rating=4.2,
        cost_tier="medium"
    ),
    "omega 3": IngredientInfo(
        name="Omega-3 (EPA/DHA)",
        category="essential fatty acid",
        benefits=["heart health", "brain function", "anti-inflammatory"],
        concerns=["fishy burps", "blood thinning"],
        common_products=["softgels", "liquids"],
        efficacy_rating=4.5,
        cost_tier="medium"
    ),
    "vitamin d3": IngredientInfo(
        name="Vitamin D3 (Cholecalciferol)",
        category="vitamin",
        benefits=["bone health", "immunity", "mood", "widespread deficiency in India"],
        concerns=["toxicity at very high doses"],
        common_products=["tablets", "drops", "softgels"],
        efficacy_rating=4.7,
        cost_tier="low"
    ),
    "zinc": IngredientInfo(
        name="Zinc",
        category="mineral",
        benefits=["immunity", "skin health", "testosterone support"],
        concerns=["nausea on empty stomach", "copper depletion"],
        common_products=["tablets", "lozenges"],
        efficacy_rating=4.3,
        cost_tier="low"
    ),
    "probiotics": IngredientInfo(
        name="Probiotics",
        category="gut health",
        benefits=["digestive health", "immunity", "skin-gut axis"],
        concerns=["strain-specific benefits", "cold storage needed"],
        common_products=["capsules", "powders", "drinks"],
        efficacy_rating=4.0,
        cost_tier="medium"
    ),
    "collagen": IngredientInfo(
        name="Collagen Peptides",
        category="protein",
        benefits=["skin elasticity", "joint health", "hair/nail strength"],
        concerns=["absorption debate", "not vegan"],
        common_products=["powders", "drinks", "gummies"],
        efficacy_rating=3.8,
        cost_tier="medium"
    ),
}


# ═══════════════════════════════════════════════════════════════════════════════
# COMPETITOR FORMULATION DATABASE
# ═══════════════════════════════════════════════════════════════════════════════

COMPETITOR_PRODUCTS: Dict[str, Dict[str, Any]] = {
    # Skincare
    "minimalist_vitamin_c": {
        "brand": "Minimalist",
        "name": "10% Vitamin C Face Serum",
        "price": 599,
        "key_ingredients": ["vitamin c", "hyaluronic acid"],
        "category": "bw_face"
    },
    "minimalist_niacinamide": {
        "brand": "Minimalist",
        "name": "10% Niacinamide Face Serum",
        "price": 599,
        "key_ingredients": ["niacinamide", "zinc"],
        "category": "bw_face"
    },
    "plum_green_tea": {
        "brand": "Plum",
        "name": "Green Tea Face Wash",
        "price": 385,
        "key_ingredients": ["green tea", "glycolic acid"],
        "category": "bw_face"
    },
    "derma_co_salicylic": {
        "brand": "The Derma Co",
        "name": "1% Salicylic Acid Gel",
        "price": 349,
        "key_ingredients": ["salicylic acid"],
        "category": "bw_face"
    },
    # Haircare
    "man_matters_minoxidil": {
        "brand": "Man Matters",
        "name": "5% Minoxidil Solution",
        "price": 599,
        "key_ingredients": ["minoxidil"],
        "category": "mm_hair"
    },
    "mamaearth_onion": {
        "brand": "Mamaearth",
        "name": "Onion Hair Oil",
        "price": 499,
        "key_ingredients": ["onion extract", "bhringraj"],
        "category": "mm_hair"
    },
    "wow_onion": {
        "brand": "WOW",
        "name": "Onion Black Seed Hair Oil",
        "price": 549,
        "key_ingredients": ["onion extract", "black seed oil"],
        "category": "mm_hair"
    },
    # Supplements
    "muscleblaze_whey": {
        "brand": "MuscleBlaze",
        "name": "Biozyme Whey Protein",
        "price": 2499,
        "key_ingredients": ["whey protein"],
        "category": "mm_nutrition"
    },
    "healthkart_ashwagandha": {
        "brand": "HealthKart",
        "name": "Ashwagandha Capsules",
        "price": 449,
        "key_ingredients": ["ashwagandha"],
        "category": "mm_nutrition"
    },
}


class IngredientIntelligence:
    """
    Provides ingredient lookup and formulation intelligence.
    """

    def __init__(self):
        self.skincare_db = SKINCARE_INGREDIENTS
        self.haircare_db = HAIRCARE_INGREDIENTS
        self.supplement_db = SUPPLEMENT_INGREDIENTS
        self.competitor_db = COMPETITOR_PRODUCTS

    def lookup_ingredient(self, ingredient_name: str) -> Optional[IngredientInfo]:
        """Look up an ingredient across all databases."""
        name_lower = ingredient_name.lower().strip()
        
        # Check all databases
        for db in [self.skincare_db, self.haircare_db, self.supplement_db]:
            if name_lower in db:
                return db[name_lower]
            # Partial match
            for key, info in db.items():
                if name_lower in key or key in name_lower:
                    return info
        return None

    def get_ingredients_for_category(self, category: str) -> List[IngredientInfo]:
        """Get recommended ingredients for a category."""
        category_mapping = {
            "mm_hair": self.haircare_db,
            "mm_beard": self.haircare_db,
            "bw_hair": self.haircare_db,
            "bw_face": self.skincare_db,
            "mm_skin": self.skincare_db,
            "mm_nutrition": self.supplement_db,
            "bw_health": self.supplement_db,
            "lj_kids": self.supplement_db,
        }
        
        db = category_mapping.get(category, self.skincare_db)
        return list(db.values())

    def get_top_ingredients(self, category: str, n: int = 5) -> List[IngredientInfo]:
        """Get top N ingredients by efficacy for a category."""
        ingredients = self.get_ingredients_for_category(category)
        sorted_ingredients = sorted(ingredients, key=lambda x: x.efficacy_rating, reverse=True)
        return sorted_ingredients[:n]

    def _normalize_category_for_competitors(self, category: str) -> List[str]:
        """Map category to competitor product categories."""
        category_groups = {
            # Skincare categories
            "skincare": ["bw_face", "mm_skin"],
            "bw_face": ["bw_face"],
            "mm_skin": ["mm_skin", "bw_face"],
            # Haircare categories
            "haircare": ["mm_hair", "bw_hair"],
            "mm_hair": ["mm_hair"],
            "mm_beard": ["mm_hair", "mm_beard"],
            "bw_hair": ["bw_hair", "mm_hair"],
            # Supplement categories
            "supplements": ["mm_nutrition", "bw_health", "lj_kids"],
            "mm_nutrition": ["mm_nutrition"],
            "bw_health": ["bw_health", "mm_nutrition"],
            "lj_kids": ["lj_kids"],
        }
        return category_groups.get(category, [category])

    def find_competitors(self, category: str) -> List[Dict[str, Any]]:
        """Find competitor products for a category."""
        target_categories = self._normalize_category_for_competitors(category)
        return [
            product for product in self.competitor_db.values()
            if product["category"] in target_categories
        ]

    def get_competitor_price_range(self, category: str) -> Dict[str, float]:
        """Get price range for competitors in a category."""
        competitors = self.find_competitors(category)
        if not competitors:
            return {"min": 0, "max": 0, "avg": 0}
        
        prices = [c["price"] for c in competitors]
        return {
            "min": min(prices),
            "max": max(prices),
            "avg": sum(prices) / len(prices)
        }

    def suggest_formulation(self, category: str, pain_point: str) -> Dict[str, Any]:
        """Suggest a formulation based on category and pain point."""
        top_ingredients = self.get_top_ingredients(category, 3)
        price_range = self.get_competitor_price_range(category)
        
        # Build formulation suggestion
        suggestion = {
            "primary_actives": [ing.name for ing in top_ingredients],
            "benefits": list(set(
                benefit for ing in top_ingredients for benefit in ing.benefits[:2]
            )),
            "concerns_to_address": list(set(
                concern for ing in top_ingredients for concern in ing.concerns[:1]
            )),
            "avg_efficacy": sum(ing.efficacy_rating for ing in top_ingredients) / len(top_ingredients),
            "suggested_price_range": f"₹{int(price_range['min'] * 0.9)}-₹{int(price_range['max'] * 1.1)}",
            "competitor_avg_price": f"₹{int(price_range['avg'])}"
        }
        
        return suggestion

    def validate_formulation(self, ingredients: List[str]) -> Dict[str, Any]:
        """Validate a proposed formulation."""
        found = []
        not_found = []
        total_efficacy = 0
        concerns = []
        
        for ing_name in ingredients:
            info = self.lookup_ingredient(ing_name)
            if info:
                found.append(info)
                total_efficacy += info.efficacy_rating
                concerns.extend(info.concerns)
            else:
                not_found.append(ing_name)
        
        return {
            "valid_ingredients": len(found),
            "unknown_ingredients": not_found,
            "avg_efficacy": total_efficacy / len(found) if found else 0,
            "all_concerns": list(set(concerns)),
            "recommendation": "Strong formulation" if total_efficacy / max(len(found), 1) > 4.0 else "Consider stronger actives"
        }


# Singleton instance
_ingredient_intelligence: Optional[IngredientIntelligence] = None


def get_ingredient_intelligence() -> IngredientIntelligence:
    """Get singleton ingredient intelligence instance."""
    global _ingredient_intelligence
    if _ingredient_intelligence is None:
        _ingredient_intelligence = IngredientIntelligence()
    return _ingredient_intelligence
