"""
Project Prism — Concept Generator

LLM-based product concept generation using Groq + RAG.
Generates structured product concepts with cited consumer evidence.
"""

import json
import logging
from typing import List, Optional

from config.settings import settings
from models import OpportunityScore, ProductConcept
from generation.rag_pipeline import RAGPipeline
from analysis.ingredient_intelligence import get_ingredient_intelligence
from analysis.nutrition_scoring import get_nutrition_scorer

logger = logging.getLogger("Project Prism.generation.concept_generator")

CONCEPT_SYSTEM_PROMPT = """You are Project Prism, an expert product innovation engine for Indian wellness and personal care brands (Man Matters, Be Bodywise, Little Joys).

Your task is to generate a COMPLETE product concept with pricing, unit economics, and marketing plan based on real consumer complaints, reviews, and market data.

CRITICAL RULES:
1. Every claim MUST be supported by the consumer evidence provided.
2. You MUST cite at least 3 specific consumer quotes as evidence.
3. Output MUST be valid JSON matching the exact schema below.
4. Price bands must be realistic for Indian D2C market (₹299-₹1999 typical range).
5. Marketing plans must be actionable and specific to Indian digital landscape.
6. All estimates must be grounded in Indian market realities.

BRAND PORTFOLIO GUIDE:
- Man Matters: Men's wellness (hair, beard, performance, skin, nutrition)
- Be Bodywise: Women's wellness (hair, skin, hormonal health, body care)
- Little Joys: Kids nutrition and wellness

OUTPUT SCHEMA (strict JSON):
{
    "product_name": "string - catchy, market-ready product name",
    "target_persona": "string - specific buyer persona with demographics (age, location, income, behaviors)",
    "core_pain_point": "string - the primary consumer pain point this solves",
    "formulation_direction": "string - key ingredients and formulation approach",
    "suggested_format": "string - product format (serum, shampoo, cream, gummies, etc.)",
    "suggested_price_band": "string - price range in INR (e.g., ₹399–₹599)",
    "competitive_positioning": "string - how this differs from existing products",
    "cited_evidence": ["list of 3-5 consumer quotes that support this concept"],
    
    "recommended_mrp": "string - recommended MRP (e.g., ₹599)",
    "introductory_price": "string - launch price with discount (e.g., ₹449 - 25% off)",
    "bundle_pricing": "string - combo/subscription pricing (e.g., ₹999 for 2-month supply)",
    "competitor_price_comparison": "string - how pricing compares to competitors",
    
    "estimated_cogs": "string - cost of goods estimate (e.g., ₹120-150 per unit)",
    "estimated_margin": "string - gross margin percentage (e.g., 70-75%)",
    
    "launch_strategy": "string - go-to-market approach (soft launch, exclusive launch, etc.)",
    "primary_channels": ["list of 3-5 marketing channels - Instagram, YouTube, etc."],
    "target_influencer_type": "string - specific influencer category (e.g., dermatologists with 50K-200K followers)",
    "initial_campaign_hook": "string - launch campaign concept (e.g., 60-day visible results guarantee)",
    "content_themes": ["list of 3-5 content angles for marketing"],
    "estimated_cac": "string - customer acquisition cost estimate (e.g., ₹300-500)",
    
    "target_market_size": "string - addressable market in India (e.g., 5M urban men aged 25-35)",
    "year_1_revenue_potential": "string - realistic Year 1 revenue (e.g., ₹3-5 Cr)",
    
    "recommended_brand": "string - Man Matters, Be Bodywise, or Little Joys",
    "brand_fit_rationale": "string - why this brand is the best fit"
}

Generate exactly ONE comprehensive product concept per request."""

CONCEPT_USER_PROMPT_TEMPLATE = """
CATEGORY: {category}

MARKET OPPORTUNITY:
- Topic: {topic_label}
- Complaint Volume: {complaint_count} consumer complaints
- Growth Rate: {growth_rate:.1%} (complaint trend)
- Key Themes: {keywords}

CONSUMER EVIDENCE:
{evidence}

REPRESENTATIVE COMPLAINTS:
{complaints}

INGREDIENT INTELLIGENCE:
{ingredient_context}

COMPETITOR LANDSCAPE:
{competitor_context}

{nutrition_context}

INDIAN MARKET CONTEXT:
- D2C brands typically price between ₹299-₹1499 for personal care
- Average CAC on Instagram/Facebook: ₹200-500
- Competitor brands: Mamaearth, WOW, Minimalist, Plum, The Derma Co
- Popular formats: serums, oils, gummies, tablets, creams

Generate a COMPLETE product concept including:
1. Product details (name, formulation using recommended ingredients, format)
2. Pricing strategy (MRP, launch price, bundle options) - use competitor price data
3. Unit economics estimate (COGS, margins)
4. Marketing plan (channels, influencers, campaign hook)
5. Market sizing and revenue potential
6. Brand recommendation (Man Matters / Be Bodywise / Little Joys)

Respond with ONLY valid JSON, no markdown or explanation.
"""


class ConceptGenerator:
    """
    Generates product concepts using Groq LLM + RAG retrieval.
    Enhanced with ingredient intelligence and nutrition scoring.
    """

    def __init__(self):
        self.rag = RAGPipeline()
        self._client = None
        self.ingredient_intel = get_ingredient_intelligence()
        self.nutrition_scorer = get_nutrition_scorer()

    def _get_ingredient_context(self, category: str, topic: str) -> str:
        """Get ingredient intelligence for the category."""
        try:
            top_ingredients = self.ingredient_intel.get_top_ingredients(category, 5)
            if not top_ingredients:
                return "No specific ingredient recommendations available."
            
            lines = ["Top recommended ingredients for this category:"]
            for ing in top_ingredients:
                lines.append(f"  - {ing.name} (Efficacy: {ing.efficacy_rating}/5, Cost: {ing.cost_tier})")
                lines.append(f"    Benefits: {', '.join(ing.benefits[:3])}")
            
            return "\n".join(lines)
        except Exception as e:
            logger.debug(f"Ingredient context error: {e}")
            return ""

    def _get_competitor_context(self, category: str) -> str:
        """Get competitor landscape for the category."""
        try:
            competitors = self.ingredient_intel.find_competitors(category)
            price_range = self.ingredient_intel.get_competitor_price_range(category)
            
            if not competitors:
                return "Limited competitor data available."
            
            lines = [
                f"Competitor price range: ₹{price_range['min']:.0f} - ₹{price_range['max']:.0f} (avg: ₹{price_range['avg']:.0f})",
                "Key competitors:"
            ]
            for comp in competitors[:5]:
                lines.append(f"  - {comp['brand']} {comp['name']}: ₹{comp['price']}")
                if comp.get('key_ingredients'):
                    lines.append(f"    Key ingredients: {', '.join(comp['key_ingredients'])}")
            
            return "\n".join(lines)
        except Exception as e:
            logger.debug(f"Competitor context error: {e}")
            return ""

    def _get_nutrition_context(self, category: str) -> str:
        """Get nutrition scoring context for supplement categories."""
        # Only for nutrition/supplement categories
        nutrition_categories = ["mm_nutrition", "bw_health", "lj_kids"]
        if category not in nutrition_categories:
            return ""
        
        try:
            recs = self.nutrition_scorer.get_category_recommendations(category)
            
            lines = [
                "NUTRITION SCORING GUIDANCE:",
                f"Focus nutrients: {', '.join(recs.get('focus_nutrients', []))}",
                f"Avoid: {', '.join(recs.get('avoid', []))}",
                f"Trending: {', '.join(recs.get('trending', []))}",
                f"Target NRF score: {recs.get('target_nrf', 40)}+ (higher = better nutritional profile)"
            ]
            
            return "\n".join(lines)
        except Exception as e:
            logger.debug(f"Nutrition context error: {e}")
            return ""

    def _get_groq_client(self):
        """Lazy-initialize Groq client."""
        if self._client is None:
            from groq import Groq

            self._client = Groq(api_key=settings.groq.api_key)
        return self._client

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """Call Groq LLM and return raw response text."""
        client = self._get_groq_client()

        try:
            response = client.chat.completions.create(
                model=settings.groq.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=settings.groq.temperature,
                max_tokens=settings.groq.max_tokens,
                response_format={"type": "json_object"},
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Groq API error: {e}")
            raise

    def _parse_concept(self, raw_json: str, category: str, score: float) -> Optional[ProductConcept]:
        """Parse LLM JSON response into ProductConcept."""
        try:
            data = json.loads(raw_json)
            return ProductConcept(
                # Core product details
                product_name=data.get("product_name", "Unnamed Product"),
                target_persona=data.get("target_persona", ""),
                core_pain_point=data.get("core_pain_point", ""),
                formulation_direction=data.get("formulation_direction", ""),
                suggested_format=data.get("suggested_format", ""),
                suggested_price_band=data.get("suggested_price_band", ""),
                competitive_positioning=data.get("competitive_positioning", ""),
                opportunity_score=score,
                cited_evidence=data.get("cited_evidence", []),
                category=category,
                
                # Pricing strategy
                recommended_mrp=data.get("recommended_mrp", ""),
                introductory_price=data.get("introductory_price", ""),
                bundle_pricing=data.get("bundle_pricing", ""),
                competitor_price_comparison=data.get("competitor_price_comparison", ""),
                
                # Unit economics
                estimated_cogs=data.get("estimated_cogs", ""),
                estimated_margin=data.get("estimated_margin", ""),
                
                # Marketing plan
                launch_strategy=data.get("launch_strategy", ""),
                primary_channels=data.get("primary_channels", []),
                target_influencer_type=data.get("target_influencer_type", ""),
                initial_campaign_hook=data.get("initial_campaign_hook", ""),
                content_themes=data.get("content_themes", []),
                estimated_cac=data.get("estimated_cac", ""),
                
                # Market sizing
                target_market_size=data.get("target_market_size", ""),
                year_1_revenue_potential=data.get("year_1_revenue_potential", ""),
                
                # Brand fit
                recommended_brand=data.get("recommended_brand", ""),
                brand_fit_rationale=data.get("brand_fit_rationale", ""),
            )
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse concept JSON: {e}")
            logger.debug(f"Raw response: {raw_json[:500]}")
            return None

    def generate_concept(
        self,
        opportunity: OpportunityScore,
        category: str,
    ) -> Optional[ProductConcept]:
        """
        Generate a single product concept for an opportunity.

        Args:
            opportunity: The scored opportunity to generate a concept for.
            category: Product category.

        Returns:
            ProductConcept or None if generation fails.
        """
        cluster = opportunity.cluster

        # Retrieve consumer evidence from RAG
        evidence = self.rag.get_consumer_evidence(
            topic=cluster.topic_label,
            category=category,
            n_quotes=5,
        )

        # Build intelligence context
        ingredient_context = self._get_ingredient_context(category, cluster.topic_label)
        competitor_context = self._get_competitor_context(category)
        nutrition_context = self._get_nutrition_context(category)

        # Build prompt
        user_prompt = CONCEPT_USER_PROMPT_TEMPLATE.format(
            category=category,
            topic_label=cluster.topic_label,
            complaint_count=cluster.complaint_count,
            growth_rate=cluster.growth_rate,
            keywords=", ".join(cluster.keywords[:10]),
            evidence="\n".join(f"  - {e}" for e in evidence),
            complaints="\n".join(
                f"  - \"{t}\"" for t in cluster.representative_texts[:5]
            ),
            ingredient_context=ingredient_context,
            competitor_context=competitor_context,
            nutrition_context=nutrition_context,
        )

        logger.info(f"Generating concept for: {cluster.topic_label}")

        try:
            raw_response = self._call_llm(CONCEPT_SYSTEM_PROMPT, user_prompt)
            concept = self._parse_concept(
                raw_response, category, opportunity.opportunity_score
            )
            if concept:
                logger.info(f"Generated concept: {concept.product_name}")
            return concept
        except Exception as e:
            logger.error(f"Concept generation failed for '{cluster.topic_label}': {e}")
            return None

    def generate_concepts(
        self,
        opportunities: List[OpportunityScore],
        category: str,
        max_concepts: int = 10,
    ) -> List[ProductConcept]:
        """
        Generate concepts for the top opportunities.

        Args:
            opportunities: Ranked opportunities from gap detection.
            category: Product category.
            max_concepts: Maximum number of concepts to generate.

        Returns:
            List of ProductConcept objects.
        """
        logger.info(
            f"Generating up to {max_concepts} concepts for '{category}' "
            f"from {len(opportunities)} opportunities"
        )

        concepts: List[ProductConcept] = []
        for opp in opportunities[:max_concepts]:
            concept = self.generate_concept(opp, category)
            if concept:
                concepts.append(concept)

        logger.info(f"Generated {len(concepts)} concepts for '{category}'")
        return concepts
