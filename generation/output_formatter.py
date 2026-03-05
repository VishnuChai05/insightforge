"""
Project Prism — Output Formatter

Converts raw JSON concepts into formatted product briefs.
"""

import logging
from typing import List

from models import ProductBrief, ProductConcept

logger = logging.getLogger("Project Prism.generation.output_formatter")


class OutputFormatter:
    """Formats product concepts and briefs into structured output."""

    @staticmethod
    def concept_to_dict(concept: ProductConcept) -> dict:
        """Convert a concept to a clean dictionary."""
        return {
            # Core product details
            "product_name": concept.product_name,
            "target_persona": concept.target_persona,
            "core_pain_point": concept.core_pain_point,
            "formulation_direction": concept.formulation_direction,
            "suggested_format": concept.suggested_format,
            "suggested_price_band": concept.suggested_price_band,
            "competitive_positioning": concept.competitive_positioning,
            "opportunity_score": concept.opportunity_score,
            "cited_evidence": concept.cited_evidence,
            "category": concept.category,
            
            # Pricing strategy
            "recommended_mrp": concept.recommended_mrp,
            "introductory_price": concept.introductory_price,
            "bundle_pricing": concept.bundle_pricing,
            "competitor_price_comparison": concept.competitor_price_comparison,
            
            # Unit economics
            "estimated_cogs": concept.estimated_cogs,
            "estimated_margin": concept.estimated_margin,
            
            # Marketing plan
            "launch_strategy": concept.launch_strategy,
            "primary_channels": concept.primary_channels,
            "target_influencer_type": concept.target_influencer_type,
            "initial_campaign_hook": concept.initial_campaign_hook,
            "content_themes": concept.content_themes,
            "estimated_cac": concept.estimated_cac,
            
            # Market sizing
            "target_market_size": concept.target_market_size,
            "year_1_revenue_potential": concept.year_1_revenue_potential,
            
            # Brand fit
            "recommended_brand": concept.recommended_brand,
            "brand_fit_rationale": concept.brand_fit_rationale,
        }

    @staticmethod
    def brief_to_dict(brief: ProductBrief) -> dict:
        """Convert a full product brief to a dictionary."""
        return brief.model_dump(mode="json")

    @staticmethod
    def concepts_summary(concepts: List[ProductConcept]) -> str:
        """Generate a comprehensive text summary of all concepts."""
        lines = [f"## Project Prism — {len(concepts)} Product Concepts\n"]
        for i, c in enumerate(concepts, 1):
            lines.append(f"### Concept #{i}: {c.product_name}")
            lines.append(f"**Category:** {c.category}")
            if c.recommended_brand:
                lines.append(f"**Recommended Brand:** {c.recommended_brand}")
            lines.append("")
            
            # Product Details
            lines.append("#### 📦 Product Details")
            lines.append(f"- **Target Persona:** {c.target_persona}")
            lines.append(f"- **Pain Point:** {c.core_pain_point}")
            lines.append(f"- **Format:** {c.suggested_format}")
            lines.append(f"- **Formulation:** {c.formulation_direction}")
            lines.append(f"- **Positioning:** {c.competitive_positioning}")
            lines.append(f"- **Opportunity Score:** {c.opportunity_score:.2f}")
            lines.append("")
            
            # Pricing Strategy
            lines.append("#### 💰 Pricing Strategy")
            lines.append(f"- **Recommended MRP:** {c.recommended_mrp or c.suggested_price_band}")
            if c.introductory_price:
                lines.append(f"- **Launch Price:** {c.introductory_price}")
            if c.bundle_pricing:
                lines.append(f"- **Bundle/Subscription:** {c.bundle_pricing}")
            if c.competitor_price_comparison:
                lines.append(f"- **vs Competitors:** {c.competitor_price_comparison}")
            lines.append("")
            
            # Unit Economics
            if c.estimated_cogs or c.estimated_margin:
                lines.append("#### 📊 Unit Economics")
                if c.estimated_cogs:
                    lines.append(f"- **Estimated COGS:** {c.estimated_cogs}")
                if c.estimated_margin:
                    lines.append(f"- **Gross Margin:** {c.estimated_margin}")
                if c.estimated_cac:
                    lines.append(f"- **Estimated CAC:** {c.estimated_cac}")
                lines.append("")
            
            # Marketing Plan
            if c.launch_strategy or c.primary_channels:
                lines.append("#### 📣 Marketing Plan")
                if c.launch_strategy:
                    lines.append(f"- **Launch Strategy:** {c.launch_strategy}")
                if c.primary_channels:
                    lines.append(f"- **Channels:** {', '.join(c.primary_channels)}")
                if c.target_influencer_type:
                    lines.append(f"- **Influencer Type:** {c.target_influencer_type}")
                if c.initial_campaign_hook:
                    lines.append(f"- **Campaign Hook:** {c.initial_campaign_hook}")
                if c.content_themes:
                    lines.append(f"- **Content Themes:** {', '.join(c.content_themes)}")
                lines.append("")
            
            # Market Sizing
            if c.target_market_size or c.year_1_revenue_potential:
                lines.append("#### 📈 Market Opportunity")
                if c.target_market_size:
                    lines.append(f"- **Target Market:** {c.target_market_size}")
                if c.year_1_revenue_potential:
                    lines.append(f"- **Year 1 Revenue Potential:** {c.year_1_revenue_potential}")
                if c.brand_fit_rationale:
                    lines.append(f"- **Brand Fit:** {c.brand_fit_rationale}")
                lines.append("")
            
            # Evidence
            if c.cited_evidence:
                lines.append(f"#### 💬 Consumer Evidence ({len(c.cited_evidence)} citations)")
                for ev in c.cited_evidence[:5]:
                    lines.append(f"  - \"{ev}\"")
                lines.append("")
            
            lines.append("---\n")
        return "\n".join(lines)
