"""
Project Prism — Marketing Agent Orchestrator

Multi-agent orchestration system triggered post-concept generation.
Each agent accesses consumer evidence via RAG retrieval.
"""

import json
import logging
from typing import List, Optional

from config.settings import settings
from models import MarketingStrategy, ProductConcept
from generation.rag_pipeline import RAGPipeline

logger = logging.getLogger("Project Prism.marketing.orchestrator")

MARKETING_SYSTEM_PROMPT = """You are a world-class D2C marketing strategist specializing in Indian wellness and personal care brands.

You will be given a product concept and consumer evidence. Generate a complete Go-To-Market (GTM) blueprint.

OUTPUT MUST BE VALID JSON with this exact structure:
{
    "positioning": "value proposition statement",
    "value_proposition": "core value prop for the consumer",
    "differentiation": "what makes this different from existing products",
    "channel_strategy": "recommended channel approach",
    "channel_mix": {"channel_name": "strategy for that channel"},
    "creative_hooks": ["list of ad/creative hooks"],
    "ugc_scripts": ["list of UGC script concepts"],
    "influencer_clusters": ["list of influencer niches to target"],
    "seo_keywords": ["list of target SEO keywords"],
    "seo_roadmap": "SEO strategy summary"
}

Focus on Indian market specifics. Be actionable and concrete."""


class MarketingOrchestrator:
    """
    Orchestrates all marketing agents to generate a complete GTM strategy.

    In Phase 1, uses a single comprehensive LLM call.
    Can be expanded to individual agent calls in later phases.
    """

    def __init__(self):
        self.rag = RAGPipeline()
        self._client = None

    def _get_groq_client(self):
        if self._client is None:
            from groq import Groq
            self._client = Groq(api_key=settings.groq.api_key)
        return self._client

    def _call_llm(self, prompt: str) -> str:
        client = self._get_groq_client()
        response = client.chat.completions.create(
            model=settings.groq.model,
            messages=[
                {"role": "system", "content": MARKETING_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
            max_tokens=settings.groq.max_tokens,
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content

    def generate_strategy(
        self, concept: ProductConcept
    ) -> Optional[MarketingStrategy]:
        """
        Generate a complete marketing strategy for a product concept.

        Combines all 5 agent perspectives:
        1. Positioning Agent — value proposition & differentiation
        2. Channel Strategy Agent — Amazon vs D2C vs Hybrid
        3. Creative Hook Agent — ad angles & UGC scripts
        4. Influencer Mapping Agent — niche creator clusters
        5. Search Intent Agent — keyword & SEO moat strategy
        """
        # Get consumer evidence from RAG
        evidence = self.rag.get_consumer_evidence(
            topic=concept.core_pain_point,
            category=concept.category,
            n_quotes=5,
        )

        prompt = f"""
PRODUCT CONCEPT:
- Name: {concept.product_name}
- Target Persona: {concept.target_persona}
- Pain Point: {concept.core_pain_point}
- Format: {concept.suggested_format}
- Price Band: {concept.suggested_price_band}
- Formulation: {concept.formulation_direction}
- Positioning: {concept.competitive_positioning}

CONSUMER EVIDENCE:
{chr(10).join(f'  - {e}' for e in evidence)}

Generate a COMPLETE Go-To-Market strategy covering:
1. Positioning & value proposition
2. Channel strategy (Amazon India vs D2C vs Hybrid)
3. 5 creative ad hooks and 3 UGC script ideas
4. 5 influencer niche clusters to target
5. 10 SEO keywords and an SEO roadmap

Respond with ONLY valid JSON.
"""

        try:
            raw = self._call_llm(prompt)
            data = json.loads(raw)

            strategy = MarketingStrategy(
                positioning=data.get("positioning", ""),
                value_proposition=data.get("value_proposition", ""),
                differentiation=data.get("differentiation", ""),
                channel_strategy=data.get("channel_strategy", ""),
                channel_mix=data.get("channel_mix", {}),
                creative_hooks=data.get("creative_hooks", []),
                ugc_scripts=data.get("ugc_scripts", []),
                influencer_clusters=data.get("influencer_clusters", []),
                seo_keywords=data.get("seo_keywords", []),
                seo_roadmap=data.get("seo_roadmap", ""),
            )

            logger.info(f"Generated marketing strategy for '{concept.product_name}'")
            return strategy

        except Exception as e:
            logger.error(f"Marketing strategy generation failed: {e}")
            return None

    def generate_strategies(
        self, concepts: List[ProductConcept]
    ) -> List[Optional[MarketingStrategy]]:
        """Generate strategies for multiple concepts."""
        logger.info(f"Generating marketing strategies for {len(concepts)} concepts")
        strategies = []
        for concept in concepts:
            strategy = self.generate_strategy(concept)
            strategies.append(strategy)
        return strategies
