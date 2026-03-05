"""
Project Prism — Brand Matcher

Matches detected opportunities to the most appropriate Mosaic Wellness brand:
- Man Matters (Men's wellness)
- Be Bodywise (Women's wellness)  
- Little Joys (Kids' health)
- Root Labs (Ayurvedic/Unisex)
"""

import logging
import re
from typing import Dict, List, Tuple

from models import (
    BrandFit,
    MosaicBrand,
    OpportunityAlert,
    OpportunityType,
)

logger = logging.getLogger("Project Prism.radar.brand_matcher")


# ══════════════════════════════════════════════════════════════════════════════
# BRAND PROFILES
# ══════════════════════════════════════════════════════════════════════════════

BRAND_PROFILES = {
    MosaicBrand.MAN_MATTERS: {
        "name": "Man Matters",
        "target_gender": "male",
        "target_age_range": (18, 45),
        "categories": [
            "mm_hair", "mm_beard", "mm_nutrition", "mm_performance",
            "mm_skin", "mm_hygiene", "mens_haircare", "mens_skincare",
            "mens_supplements", "sexual_wellness",
        ],
        "keywords": [
            # Hair
            "hair loss", "hair fall", "baldness", "receding hairline",
            "thinning hair", "male pattern", "DHT", "minoxidil", "finasteride",
            # Beard
            "beard", "patchy beard", "beard growth", "facial hair",
            # Performance
            "testosterone", "libido", "stamina", "performance", "vitality",
            "ED", "erectile", "sexual health", "shilajit men",
            # Nutrition
            "creatine", "protein", "muscle", "gym", "workout", "bodybuilding",
            "bulking", "cutting", "gains",
            # Skin
            "men skin", "men face", "beard oil", "men grooming",
            # Hygiene
            "body odor", "intimate hygiene men", "ball powder",
        ],
        "anti_keywords": [
            "women", "female", "pregnancy", "menstrual", "period",
            "kids", "children", "baby", "toddler", "postpartum",
        ],
        "positioning": "Science-backed solutions for modern Indian men",
        "price_range": (399, 1999),
    },
    MosaicBrand.BE_BODYWISE: {
        "name": "Be Bodywise",
        "target_gender": "female",
        "target_age_range": (18, 50),
        "categories": [
            "bw_hair", "bw_body", "bw_face", "bw_sun", "bw_health",
            "womens_haircare", "womens_skincare", "womens_supplements",
        ],
        "keywords": [
            # Hair
            "hair fall women", "female hair loss", "postpartum hair",
            "PCOS hair", "biotin women", "keratin", "dandruff women",
            # Body
            "body acne", "KP", "keratosis pilaris", "strawberry legs",
            "body care women", "niacinamide body",
            # Face/Skincare
            "vitamin c serum", "retinol", "niacinamide", "hyaluronic",
            "anti aging women", "pigmentation", "dark spots", "melasma",
            # Health
            "iron deficiency", "women supplements", "period pain",
            "PCOS", "hormonal acne", "menstrual", "magnesium women",
            "sleep women", "stress women",
            # Sun
            "sunscreen", "SPF", "UV protection",
        ],
        "anti_keywords": [
            "men", "male", "beard", "testosterone", "muscle gain",
            "kids", "children", "baby", "toddler",
        ],
        "positioning": "Every body works wonders - science-backed women's wellness",
        "price_range": (299, 1499),
    },
    MosaicBrand.LITTLE_JOYS: {
        "name": "Little Joys",
        "target_gender": "unisex",
        "target_age_range": (2, 14),
        "categories": ["lj_kids"],
        "keywords": [
            "kids", "children", "child", "toddler", "baby",
            "kids vitamins", "children supplements", "kids immunity",
            "picky eater", "kids nutrition", "growth", "height",
            "kids gummies", "children multivitamin", "school age",
            "child health", "pediatric", "kids omega", "DHA kids",
            "calcium kids", "iron kids", "vitamin D kids",
            "immunity kids", "cold flu kids",
        ],
        "anti_keywords": [
            "adult", "mature", "anti-aging", "wrinkle",
            "testosterone", "libido", "sexual",
        ],
        "positioning": "Developed by Experts, Approved by Moms, Loved by Kids",
        "price_range": (299, 799),
    },
    MosaicBrand.ROOT_LABS: {
        "name": "Root Labs",
        "target_gender": "unisex",
        "target_age_range": (25, 55),
        "categories": ["rl_ayurveda", "rl_energy", "supplements", "wellness"],
        "keywords": [
            # Ayurvedic ingredients
            "shilajit", "ashwagandha", "turmeric", "curcumin",
            "sea moss", "gokshura", "brahmi", "tulsi", "triphala",
            "moringa", "giloy", "amla", "neem", "shatavari",
            # Benefits
            "ayurveda", "ayurvedic", "natural", "herbal", "adaptogen",
            "energy", "vitality", "immunity", "wellness", "holistic",
            "ancient", "traditional", "organic", "plant-based",
            # Format
            "gummies", "natural supplement",
        ],
        "anti_keywords": [
            "synthetic", "chemical", "steroid",
            "kids", "children", "baby",
        ],
        "positioning": "Handpicked in nature, Perfected in science - Ayurvedic wellness",
        "price_range": (699, 1999),  # USD converted approximate
    },
}


# Gender indicators in text
MALE_INDICATORS = [
    r"\b(man|men|male|guy|guys|bro|bros|dude|him|his|he)\b",
    r"\b(beard|testosterone|prostate|erectile|shaving)\b",
    r"\b(father|dad|husband|boyfriend|son)\b",
]

FEMALE_INDICATORS = [
    r"\b(woman|women|female|girl|girls|lady|ladies|her|she)\b",
    r"\b(pregnancy|pregnant|menstrual|period|PCOS|menopause)\b",
    r"\b(mother|mom|wife|girlfriend|daughter)\b",
]

KIDS_INDICATORS = [
    r"\b(kid|kids|child|children|toddler|baby|infant)\b",
    r"\b(school|pediatric|growth chart|picky eater)\b",
    r"\b(son|daughter|my child|our kids)\b",
]


class BrandMatcher:
    """
    Matches opportunities to the most appropriate Mosaic Wellness brand.
    """

    def __init__(self):
        self._male_patterns = [re.compile(p, re.IGNORECASE) for p in MALE_INDICATORS]
        self._female_patterns = [re.compile(p, re.IGNORECASE) for p in FEMALE_INDICATORS]
        self._kids_patterns = [re.compile(p, re.IGNORECASE) for p in KIDS_INDICATORS]

    def detect_target_demographic(self, text: str) -> Dict[str, float]:
        """
        Detect target demographic from text.
        Returns scores for male, female, kids.
        """
        male_score = sum(1 for p in self._male_patterns if p.search(text))
        female_score = sum(1 for p in self._female_patterns if p.search(text))
        kids_score = sum(1 for p in self._kids_patterns if p.search(text))
        
        total = male_score + female_score + kids_score
        if total == 0:
            return {"male": 0.33, "female": 0.33, "kids": 0.0, "unisex": 0.34}
        
        return {
            "male": male_score / total,
            "female": female_score / total,
            "kids": kids_score / total,
            "unisex": 0.0 if total > 0 else 0.5,
        }

    def calculate_keyword_match(
        self,
        text: str,
        keywords: List[str],
        anti_keywords: List[str],
    ) -> Tuple[float, List[str]]:
        """
        Calculate keyword match percentage and return matched keywords.
        Returns (score, matched_keywords).
        """
        text_lower = text.lower()
        
        # Check for anti-keywords first
        anti_matches = [kw for kw in anti_keywords if kw.lower() in text_lower]
        if anti_matches:
            # Reduce score significantly for anti-keyword matches
            anti_penalty = len(anti_matches) * 0.15
        else:
            anti_penalty = 0
        
        # Check for positive keywords
        matched = [kw for kw in keywords if kw.lower() in text_lower]
        
        if not keywords:
            return 0.0, []
        
        base_score = len(matched) / len(keywords) * 100
        final_score = max(0, base_score - (anti_penalty * 100))
        
        return final_score, matched

    def match_to_brand(
        self,
        alert: OpportunityAlert,
    ) -> List[BrandFit]:
        """
        Match an opportunity alert to Mosaic brands.
        Returns list of BrandFit sorted by fit score (descending).
        """
        # Combine all text for analysis
        combined_text = " ".join([
            alert.title,
            alert.pain_point,
            " ".join(alert.consumer_quotes),
            " ".join(alert.keywords),
        ])
        
        # Detect demographics
        demographics = self.detect_target_demographic(combined_text)
        
        fits = []
        
        for brand, profile in BRAND_PROFILES.items():
            # Start with base score
            score = 50.0
            reasons = []
            
            # 1. Keyword matching (40% weight)
            kw_score, matched_kw = self.calculate_keyword_match(
                combined_text,
                profile["keywords"],
                profile["anti_keywords"],
            )
            score += kw_score * 0.4
            if matched_kw:
                reasons.append(f"Keywords match: {', '.join(matched_kw[:3])}")
            
            # 2. Demographic alignment (30% weight)
            target_gender = profile["target_gender"]
            if target_gender == "male":
                demo_score = demographics["male"] * 100
            elif target_gender == "female":
                demo_score = demographics["female"] * 100
            elif target_gender == "unisex":
                if brand == MosaicBrand.LITTLE_JOYS:
                    demo_score = demographics["kids"] * 100
                else:
                    demo_score = (1 - demographics["kids"]) * 50  # Prefer non-kids
            else:
                demo_score = 50
            
            score += demo_score * 0.3
            
            if demo_score > 30:
                if target_gender == "male":
                    reasons.append("Strong male demographic signals")
                elif target_gender == "female":
                    reasons.append("Strong female demographic signals")
                elif brand == MosaicBrand.LITTLE_JOYS:
                    reasons.append("Kids/children demographic signals")
            
            # 3. Category alignment (20% weight)
            category_match = any(
                cat in alert.affected_category.lower() 
                for cat in profile["categories"]
            )
            if category_match:
                score += 20
                reasons.append(f"Category alignment: {alert.affected_category}")
            
            # 4. Opportunity type fit (10% weight)
            if brand == MosaicBrand.ROOT_LABS:
                # Root Labs is better for ingredient trends (ayurvedic)
                if alert.opportunity_type == OpportunityType.INGREDIENT_TREND:
                    score += 10
                    reasons.append("Ingredient trend fits ayurvedic positioning")
            elif brand == MosaicBrand.MAN_MATTERS:
                # Man Matters good for performance/tech innovation
                if alert.opportunity_type == OpportunityType.TECH_INNOVATION:
                    score += 5
                    reasons.append("Tech innovation aligns with science-backed positioning")
            
            # Cap score at 100
            score = min(100, max(0, score))
            
            # Determine category alignment
            category_alignment = ""
            for cat in profile["categories"]:
                if any(kw.lower() in combined_text.lower() for kw in profile["keywords"][:5]):
                    category_alignment = cat
                    break
            
            fits.append(
                BrandFit(
                    brand=brand,
                    fit_score=round(score, 1),
                    fit_reasons=reasons,
                    category_alignment=category_alignment or profile["categories"][0],
                    target_audience_match=demo_score > 30,
                    brand_positioning_match=kw_score > 20,
                )
            )
        
        # Sort by fit score descending
        fits.sort(key=lambda x: x.fit_score, reverse=True)
        
        return fits

    def get_best_brand(self, alert: OpportunityAlert) -> Tuple[MosaicBrand, BrandFit]:
        """Get the best matching brand for an opportunity."""
        fits = self.match_to_brand(alert)
        best_fit = fits[0] if fits else None
        return (best_fit.brand, best_fit) if best_fit else (MosaicBrand.MAN_MATTERS, None)

    def get_brand_category(self, brand: MosaicBrand, keywords: List[str]) -> str:
        """Determine the specific brand category based on keywords."""
        profile = BRAND_PROFILES.get(brand, {})
        categories = profile.get("categories", [])
        
        keyword_text = " ".join(keywords).lower()
        
        # Category keyword mapping
        category_keywords = {
            # Man Matters
            "mm_hair": ["hair", "hairfall", "baldness", "minoxidil"],
            "mm_beard": ["beard", "facial hair"],
            "mm_nutrition": ["creatine", "protein", "muscle", "nutrition"],
            "mm_performance": ["testosterone", "libido", "performance", "stamina"],
            "mm_skin": ["skin", "face", "acne"],
            "mm_hygiene": ["hygiene", "odor", "intimate"],
            # Be Bodywise
            "bw_hair": ["hair", "hairfall", "biotin", "keratin"],
            "bw_body": ["body", "KP", "body acne"],
            "bw_face": ["face", "serum", "retinol", "vitamin c"],
            "bw_sun": ["sunscreen", "SPF", "UV"],
            "bw_health": ["supplement", "iron", "magnesium", "sleep"],
            # Little Joys
            "lj_kids": ["kids", "children", "child"],
            # Root Labs
            "rl_ayurveda": ["shilajit", "ashwagandha", "ayurved", "herbal"],
            "rl_energy": ["energy", "vitality"],
        }
        
        for cat in categories:
            cat_kws = category_keywords.get(cat, [])
            if any(kw in keyword_text for kw in cat_kws):
                return cat
        
        return categories[0] if categories else ""

    def get_price_range(self, brand: MosaicBrand) -> Tuple[int, int]:
        """Get the typical price range for a brand."""
        profile = BRAND_PROFILES.get(brand, {})
        return profile.get("price_range", (399, 999))
