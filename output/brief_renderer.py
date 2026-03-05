"""
Project Prism — Product Brief Renderer

Renders the final Structured Product Brief as Markdown and JSON.
Combines all module outputs into a single deliverable.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List

from models import ProductBrief

logger = logging.getLogger("Project Prism.output.brief_renderer")


class BriefRenderer:
    """Renders ProductBrief objects into Markdown and JSON output."""

    @staticmethod
    def to_markdown(brief: ProductBrief) -> str:
        """Render a single product brief as Markdown."""
        c = brief.concept
        lines = [
            f"# 📦 {c.product_name}",
            f"**Category:** {c.category}  ",
            f"**Opportunity Score:** {c.opportunity_score:.4f}  ",
            f"**Generated:** {brief.generated_at.strftime('%Y-%m-%d %H:%M')}",
            "",
            "---",
            "",
            "## 🎯 Product Overview",
            f"- **Target Persona:** {c.target_persona}",
            f"- **Core Pain Point:** {c.core_pain_point}",
            f"- **Format:** {c.suggested_format}",
            f"- **Price Band:** {c.suggested_price_band}",
            f"- **Formulation:** {c.formulation_direction}",
            f"- **Competitive Positioning:** {c.competitive_positioning}",
            "",
        ]

        # Cited Evidence
        if c.cited_evidence:
            lines.append("## 📊 Consumer Evidence")
            for i, ev in enumerate(c.cited_evidence, 1):
                lines.append(f"{i}. {ev}")
            lines.append("")

        # Unit Economics
        if brief.unit_economics:
            ue = brief.unit_economics
            lines.extend([
                "## 💰 Unit Economics",
                f"| Metric | Value |",
                f"|---|---|",
                f"| **MRP** | ₹{ue.mrp:.0f} |",
                f"| **COGS** | ₹{ue.cogs.total_cogs:.0f} |",
                f"| **Gross Margin** | {ue.gross_margin:.1%} |",
                f"| **Contribution Margin** | {ue.contribution_margin:.1%} |",
                f"| **CAC Range** | ₹{ue.estimated_cac_low:.0f} – ₹{ue.estimated_cac_high:.0f} |",
                f"| **Break-even ROAS** | {ue.breakeven_roas:.2f} |",
                f"| **Break-even Units** | {ue.breakeven_units:,} |",
                f"| **First Batch Capital** | ₹{ue.first_batch_capital:,.0f} |",
                f"| **Working Capital** | ₹{ue.working_capital:,.0f} |",
                "",
                "### COGS Breakdown",
                f"| Component | Cost (₹) |",
                f"|---|---|",
                f"| Ingredients | {ue.cogs.ingredient_cost:.0f} |",
                f"| Packaging | {ue.cogs.packaging_cost:.0f} |",
                f"| Manufacturing | {ue.cogs.manufacturing_cost:.0f} |",
                f"| Logistics | {ue.cogs.logistics_cost:.0f} |",
                f"| Platform Fees | {ue.cogs.platform_fees:.0f} |",
                f"| **Total** | **{ue.cogs.total_cogs:.0f}** |",
                "",
            ])

            # Sensitivity
            if ue.sensitivity_analysis:
                sa = ue.sensitivity_analysis
                lines.extend([
                    "### Sensitivity Analysis (±15% CAC)",
                    f"| Scenario | CAC | Profit/Unit |",
                    f"|---|---|---|",
                    f"| Optimistic | ₹{sa.get('optimistic_cac', 0):.0f} | ₹{sa.get('optimistic_profit_per_unit', 0):.0f} |",
                    f"| Base | ₹{sa.get('base_cac', 0):.0f} | ₹{sa.get('base_profit_per_unit', 0):.0f} |",
                    f"| Pessimistic | ₹{sa.get('pessimistic_cac', 0):.0f} | ₹{sa.get('pessimistic_profit_per_unit', 0):.0f} |",
                    "",
                ])

        # Sourcing
        if brief.sourcing:
            lines.append("## 🧪 Raw Material Sourcing")
            for mat in brief.sourcing:
                lines.extend([
                    f"### {mat.material_name.title()}",
                    f"- **Avg Price:** ₹{mat.avg_price_per_kg:.0f}/kg" if mat.avg_price_per_kg else "- **Avg Price:** N/A",
                    f"- **Price Range:** {mat.price_range}",
                    f"- **Suppliers:** {mat.supplier_count}",
                    f"- **Availability Score:** {mat.availability_score:.0f}/100",
                    f"- **Source:** {mat.domestic_vs_import}",
                ])
                if mat.recommended_port:
                    lines.append(f"- **Import Port:** {mat.recommended_port}")
                if mat.certifications_available:
                    lines.append(f"- **Certifications:** {', '.join(mat.certifications_available)}")
                lines.append("")

        # Marketing Strategy
        if brief.marketing:
            m = brief.marketing
            lines.extend([
                "## 📣 GTM Marketing Strategy",
                f"### Positioning",
                f"{m.positioning}",
                "",
                f"### Value Proposition",
                f"{m.value_proposition}",
                "",
                f"### Differentiation",
                f"{m.differentiation}",
                "",
                f"### Channel Strategy",
                f"{m.channel_strategy}",
                "",
            ])

            if m.channel_mix:
                lines.append("### Channel Mix")
                for ch, strategy in m.channel_mix.items():
                    lines.append(f"- **{ch}:** {strategy}")
                lines.append("")

            if m.creative_hooks:
                lines.append("### Creative Hooks")
                for hook in m.creative_hooks:
                    lines.append(f"- {hook}")
                lines.append("")

            if m.ugc_scripts:
                lines.append("### UGC Scripts")
                for script in m.ugc_scripts:
                    lines.append(f"- {script}")
                lines.append("")

            if m.influencer_clusters:
                lines.append("### Influencer Clusters")
                for cluster in m.influencer_clusters:
                    lines.append(f"- {cluster}")
                lines.append("")

            if m.seo_keywords:
                lines.append("### SEO Keywords")
                lines.append(", ".join(m.seo_keywords))
                lines.append("")

            if m.seo_roadmap:
                lines.append("### SEO Roadmap")
                lines.append(m.seo_roadmap)
                lines.append("")

        # Financial viability check
        lines.extend([
            "---",
            f"**Financially Viable (>65% GM):** {'✅ Yes' if brief.is_financially_viable else '❌ No'}",
        ])

        return "\n".join(lines)

    @staticmethod
    def to_json(briefs: List[ProductBrief]) -> str:
        """Render all briefs as JSON."""
        data = [brief.model_dump(mode="json") for brief in briefs]
        return json.dumps(data, indent=2, default=str)

    @staticmethod
    def save(
        briefs: List[ProductBrief],
        output_dir: str = "./output",
        category: str = "general",
    ) -> List[str]:
        """Save briefs as Markdown and JSON files."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_files: List[str] = []

        # Save individual Markdown briefs
        for i, brief in enumerate(briefs):
            md_file = output_path / f"{category}_concept_{i+1}_{timestamp}.md"
            md_file.write_text(BriefRenderer.to_markdown(brief), encoding="utf-8")
            saved_files.append(str(md_file))

        # Save all as JSON
        json_file = output_path / f"{category}_all_concepts_{timestamp}.json"
        json_file.write_text(BriefRenderer.to_json(briefs), encoding="utf-8")
        saved_files.append(str(json_file))

        logger.info(f"Saved {len(briefs)} briefs to {output_path}")
        return saved_files
