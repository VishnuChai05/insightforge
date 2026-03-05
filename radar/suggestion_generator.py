"""
Project Prism — Product Suggestion Generator

Uses LLM to generate product suggestions from detected opportunities,
including pricing recommendations and marketing strategies.
"""

import json
import logging
import os
import re
from datetime import datetime
from typing import List, Optional

import httpx

from models import (
    BrandFit,
    MarketingRecommendation,
    MosaicBrand,
    OpportunityAlert,
    PricingRecommendation,
    ProductSuggestion,
)
from radar.brand_matcher import BRAND_PROFILES, BrandMatcher

logger = logging.getLogger("Project Prism.radar.suggestion_generator")


# ══════════════════════════════════════════════════════════════════════════════
# GROQ LLM INTEGRATION
# ══════════════════════════════════════════════════════════════════════════════

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.3-70b-versatile"


class SuggestionGenerator:
    """
    Generates product suggestions from opportunity alerts using LLM.
    """

    def __init__(self, groq_api_key: Optional[str] = None):
        self.api_key = groq_api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not set")
        self.brand_matcher = BrandMatcher()

    async def _call_groq(
        self,
        prompt: str,
        system_prompt: str,
        temperature: float = 0.7,
    ) -> str:
        """Call Groq API with given prompts."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": DEFAULT_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": 2048,
        }
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                GROQ_API_URL,
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    def _build_product_prompt(
        self,
        alert: OpportunityAlert,
        brand_fit: BrandFit,
    ) -> str:
        """Build prompt for product suggestion generation."""
        brand_profile = BRAND_PROFILES.get(brand_fit.brand, {})
        
        return f"""Based on this market opportunity, suggest a NEW PRODUCT for {brand_profile.get('name', 'Mosaic Wellness')}.

## OPPORTUNITY DETAILS:
- **Title**: {alert.title}
- **Pain Point**: {alert.pain_point}
- **Category**: {alert.affected_category}
- **Opportunity Type**: {alert.opportunity_type.value}
- **Consumer Quotes**: {'; '.join(alert.consumer_quotes[:3])}
- **Key Ingredients/Trends**: {', '.join(alert.keywords)}
- **Urgency Level**: {alert.urgency.value}
- **Signal Count**: {alert.signal_count} mentions

## BRAND CONTEXT:
- **Brand**: {brand_profile.get('name')}
- **Positioning**: {brand_profile.get('positioning')}
- **Target Audience**: {brand_profile.get('target_gender', 'unisex')} ({brand_profile.get('target_age_range', [18, 45])})
- **Category**: {brand_fit.category_alignment}
- **Price Range**: ₹{brand_profile.get('price_range', [399, 999])[0]} - ₹{brand_profile.get('price_range', [399, 999])[1]}

## OUTPUT FORMAT (JSON):
{{
    "product_name": "catchy product name",
    "product_format": "e.g., gummies, serum, capsules, powder",
    "key_ingredients": ["ingredient1", "ingredient2", "ingredient3"],
    "differentiators": ["unique selling point 1", "USP 2"],
    "target_segment": "specific target customer segment",
    "problem_solved": "clear statement of problem solved",
    "estimated_development_time_months": 3-12,
    "confidence_score": 0.0-1.0
}}

Respond ONLY with valid JSON, no other text."""

    def _build_pricing_prompt(
        self,
        product_name: str,
        product_format: str,
        brand_fit: BrandFit,
        ingredients: List[str],
    ) -> str:
        """Build prompt for pricing recommendation."""
        brand_profile = BRAND_PROFILES.get(brand_fit.brand, {})
        price_range = brand_profile.get("price_range", (399, 999))
        
        return f"""Recommend pricing strategy for this new product:

## PRODUCT:
- **Name**: {product_name}
- **Format**: {product_format}
- **Key Ingredients**: {', '.join(ingredients)}
- **Brand**: {brand_profile.get('name')}
- **Brand Price Range**: ₹{price_range[0]} - ₹{price_range[1]}

## OUTPUT FORMAT (JSON):
{{
    "suggested_mrp": {{
        "min": 499,
        "max": 799
    }},
    "pricing_strategy": "penetration|premium|competitive|value",
    "rationale": "brief explanation of pricing strategy",
    "competitor_reference": "competitor product and price for reference"
}}

Respond ONLY with valid JSON, no other text."""

    def _build_marketing_prompt(
        self,
        product_name: str,
        target_segment: str,
        differentiators: List[str],
        brand_fit: BrandFit,
        pain_point: str,
    ) -> str:
        """Build prompt for marketing strategy recommendation."""
        brand_profile = BRAND_PROFILES.get(brand_fit.brand, {})
        
        return f"""Recommend marketing strategy for this new product launch in India:

## PRODUCT:
- **Name**: {product_name}
- **Brand**: {brand_profile.get('name')}
- **Target Segment**: {target_segment}
- **Key USPs**: {', '.join(differentiators)}
- **Pain Point Addressed**: {pain_point}

## OUTPUT FORMAT (JSON):
{{
    "recommended_channels": ["YouTube", "Google Ads", "etc."],
    "key_messaging": ["message 1", "message 2"],
    "influencer_strategy": "description of influencer partnership approach",
    "content_themes": ["theme 1", "theme 2"],
    "launch_campaign_idea": "brief creative campaign concept"
}}

Respond ONLY with valid JSON, no other text."""

    def _parse_json_response(self, response: str) -> dict:
        """Parse JSON from LLM response, handling markdown code blocks."""
        # Remove markdown code blocks if present
        response = response.strip()
        if response.startswith("```"):
            # Remove first line (```json or ```)
            lines = response.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines[-1].strip() == "```":
                lines = lines[:-1]
            response = "\n".join(lines)
        
        return json.loads(response)

    async def generate_product_suggestion(
        self,
        alert: OpportunityAlert,
        brand_fit: BrandFit,
    ) -> ProductSuggestion:
        """Generate a complete product suggestion with pricing and marketing."""
        
        system_prompt = """You are a product innovation expert for Mosaic Wellness, an Indian D2C company.
You generate practical, market-ready product suggestions based on consumer insights.
Always respond with valid JSON only."""

        # 1. Generate product concept
        product_prompt = self._build_product_prompt(alert, brand_fit)
        product_response = await self._call_groq(product_prompt, system_prompt)
        
        try:
            product_data = self._parse_json_response(product_response)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse product JSON: {e}")
            # Fallback product data
            product_data = {
                "product_name": f"{alert.keywords[0].title()} Solution" if alert.keywords else "New Product",
                "product_format": "serum",
                "key_ingredients": alert.keywords[:3] if alert.keywords else [],
                "differentiators": ["scientifically formulated"],
                "target_segment": "health-conscious consumers",
                "problem_solved": alert.pain_point,
                "estimated_development_time_months": 6,
                "confidence_score": 0.5,
            }

        # 2. Generate pricing recommendation
        pricing_prompt = self._build_pricing_prompt(
            product_data["product_name"],
            product_data["product_format"],
            brand_fit,
            product_data["key_ingredients"],
        )
        pricing_response = await self._call_groq(pricing_prompt, system_prompt)
        
        try:
            pricing_data = self._parse_json_response(pricing_response)
        except json.JSONDecodeError:
            # Fallback pricing
            price_range = BRAND_PROFILES.get(brand_fit.brand, {}).get("price_range", (399, 999))
            pricing_data = {
                "suggested_mrp": {"min": price_range[0], "max": price_range[1]},
                "pricing_strategy": "competitive",
                "rationale": "Based on brand positioning and competitor analysis",
                "competitor_reference": "Market average",
            }

        # 3. Generate marketing strategy
        marketing_prompt = self._build_marketing_prompt(
            product_data["product_name"],
            product_data["target_segment"],
            product_data["differentiators"],
            brand_fit,
            alert.pain_point,
        )
        marketing_response = await self._call_groq(marketing_prompt, system_prompt)
        
        try:
            marketing_data = self._parse_json_response(marketing_response)
        except json.JSONDecodeError:
            # Fallback marketing
            marketing_data = {
                "recommended_channels": ["YouTube", "Google Ads"],
                "key_messaging": [product_data["problem_solved"]],
                "influencer_strategy": "Partner with micro-influencers in wellness space",
                "content_themes": ["transformation", "testimonials"],
                "launch_campaign_idea": "Social media challenge with user stories",
            }

        # Build final suggestion
        pricing_rec = PricingRecommendation(
            suggested_mrp_low=pricing_data["suggested_mrp"]["min"],
            suggested_mrp_high=pricing_data["suggested_mrp"]["max"],
            pricing_strategy=pricing_data.get("pricing_strategy", "competitive"),
            rationale=pricing_data.get("rationale", ""),
            competitor_price_range=pricing_data.get("competitor_reference", ""),
        )
        
        channels = marketing_data.get("recommended_channels", [])
        marketing_rec = MarketingRecommendation(
            primary_channel=channels[0] if channels else "YouTube",
            secondary_channels=channels[1:] if len(channels) > 1 else [],
            key_messages=marketing_data.get("key_messaging", []),
            influencer_type=marketing_data.get("influencer_strategy", "micro"),
            content_angles=marketing_data.get("content_themes", []),
            target_audience=product_data.get("target_segment", ""),
        )
        
        return ProductSuggestion(
            opportunity=alert,
            product_name=product_data["product_name"],
            product_description=product_data.get("problem_solved", ""),
            product_format=product_data["product_format"],
            key_ingredients=product_data["key_ingredients"],
            key_benefits=product_data.get("differentiators", []),
            differentiators=product_data["differentiators"],
            recommended_brand=brand_fit.brand,
            brand_fits=[brand_fit],
            brand_category=brand_fit.category_alignment,
            time_to_market=f"{product_data.get('estimated_development_time_months', 6)} months",
            pricing=pricing_rec,
            marketing=marketing_rec,
            confidence_score=product_data.get("confidence_score", 0.7) * 100,  # Scale to 0-100
            generated_at=datetime.utcnow(),
        )

    async def generate_suggestions_batch(
        self,
        alerts: List[OpportunityAlert],
        max_suggestions: int = 5,
    ) -> List[ProductSuggestion]:
        """Generate product suggestions for multiple alerts."""
        suggestions = []
        
        # Sort by urgency and signal count
        sorted_alerts = sorted(
            alerts,
            key=lambda a: (a.urgency.value, -a.signal_count),
        )
        
        for alert in sorted_alerts[:max_suggestions]:
            try:
                # Get best brand fit
                brand, brand_fit = self.brand_matcher.get_best_brand(alert)
                
                # Generate suggestion
                suggestion = await self.generate_product_suggestion(alert, brand_fit)
                suggestions.append(suggestion)
                
                logger.info(f"Generated suggestion: {suggestion.product_name} for {brand.value}")
                
            except Exception as e:
                logger.error(f"Failed to generate suggestion for {alert.title}: {e}")
                continue
        
        return suggestions
