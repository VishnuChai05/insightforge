"""
Project Prism — Main Pipeline & CLI Entry Point

Consumer-to-Product Intelligence Engine for Indian Wellness & Personal Care.

Usage:
    python main.py pipeline --category hair_loss
    python main.py pipeline --category acne
    python main.py scrape --category hair_loss
    python main.py analyze --category hair_loss
"""

import asyncio
import sys
from pathlib import Path
from typing import List, Optional

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import settings
from config.logging_config import setup_logging, get_logger
from models import (
    ProductBrief,
    ProductConcept,
    ReviewData,
)
from pipeline.data_cleaning import DataCleaner
from nlp.complaint_clustering import ComplaintClusteringEngine
from analysis.market_gap import MarketGapAnalyzer
from generation.rag_pipeline import RAGPipeline
from generation.concept_generator import ConceptGenerator
from generation.output_formatter import OutputFormatter
from economics.calculator import UnitEconomicsCalculator
from sourcing.aggregator import SupplierAggregator
from sourcing.scoring import AvailabilityScorer
from sourcing.import_gateway import ImportGatewayRecommender
from marketing.orchestrator import MarketingOrchestrator
from output.brief_renderer import BriefRenderer

console = Console()
logger = get_logger("main")


class ProjectPrismPipeline:
    """
    End-to-end pipeline orchestrator.

    Scraping → Cleaning → NLP → Gap Detection → Concept Generation
    → Unit Economics → Sourcing → Marketing → Product Brief
    """

    def __init__(self):
        self.cleaner = DataCleaner()
        self.nlp_engine = ComplaintClusteringEngine()
        self.market_analyzer = MarketGapAnalyzer()
        self.rag = RAGPipeline()
        self.concept_gen = ConceptGenerator()
        self.economics = UnitEconomicsCalculator()
        self.supplier_aggregator = SupplierAggregator()
        self.availability_scorer = AvailabilityScorer()
        self.import_recommender = ImportGatewayRecommender()
        self.marketing = MarketingOrchestrator()
        self.renderer = BriefRenderer()

    async def run_scraping(self, category: str, max_pages: int = 3):
        """Phase 1: Scrape consumer data."""
        from scrapers.orchestrator import ScrapingOrchestrator

        console.print(Panel(f"[bold cyan]Phase 1: Scraping '{category}'[/]"))
        orchestrator = ScrapingOrchestrator()
        result = await orchestrator.run(category, max_pages=max_pages)
        console.print(f"  ✅ Scraped: {result.summary()}")
        return result

    def run_cleaning(self, reviews: List[ReviewData]) -> List[ReviewData]:
        """Phase 2: Clean scraped data."""
        console.print(Panel("[bold cyan]Phase 2: Data Cleaning[/]"))
        cleaned = self.cleaner.clean(reviews)
        console.print(f"  ✅ Cleaned: {len(reviews)} → {len(cleaned)} reviews")
        return cleaned

    def run_nlp(self, reviews: List[ReviewData]):
        """Phase 3: NLP analysis."""
        console.print(Panel("[bold cyan]Phase 3: NLP & Complaint Clustering[/]"))
        clusters = self.nlp_engine.run(reviews)
        console.print(f"  ✅ Found {len(clusters)} complaint clusters")
        return clusters

    def run_gap_detection(self, category, clusters, reviews, trend_keywords=None):
        """Phase 4: Gap detection & opportunity scoring."""
        console.print(Panel("[bold cyan]Phase 4: Market Gap Detection[/]"))
        opportunities = self.market_analyzer.analyze(
            category, clusters, reviews, trend_keywords
        )
        console.print(f"  ✅ Scored {len(opportunities)} opportunities")

        # Display top opportunities
        if opportunities:
            table = Table(title="Top Opportunities")
            table.add_column("Rank", style="bold")
            table.add_column("Topic")
            table.add_column("Score", justify="right")
            table.add_column("Complaints", justify="right")
            table.add_column("Growth", justify="right")

            for opp in opportunities[:5]:
                table.add_row(
                    str(opp.rank),
                    opp.cluster.topic_label[:40],
                    f"{opp.opportunity_score:.4f}",
                    str(opp.cluster.complaint_count),
                    f"{opp.growth_rate:.1%}",
                )
            console.print(table)

        return opportunities

    def run_concept_generation(self, opportunities, category, max_concepts=10):
        """Phase 5: Generate product concepts."""
        console.print(Panel("[bold cyan]Phase 5: Concept Generation (Groq + RAG)[/]"))
        concepts = self.concept_gen.generate_concepts(
            opportunities, category, max_concepts
        )
        console.print(f"  ✅ Generated {len(concepts)} product concepts")
        return concepts

    def run_economics(self, concepts):
        """Phase 6: Unit economics."""
        console.print(Panel("[bold cyan]Phase 6: Unit Economics[/]"))
        economics_list = []
        for concept in concepts:
            econ = self.economics.calculate(concept)
            economics_list.append(econ)
            viable = "✅" if econ.gross_margin > 0.65 else "❌"
            console.print(
                f"  {viable} {concept.product_name}: GM={econ.gross_margin:.1%}, "
                f"MRP=₹{econ.mrp:.0f}"
            )
        return economics_list

    def run_sourcing(self, supplier_data):
        """Phase 7: Raw material intelligence."""
        console.print(Panel("[bold cyan]Phase 7: Raw Material Intelligence[/]"))
        materials = self.supplier_aggregator.aggregate(supplier_data)
        materials = self.availability_scorer.score_all(materials)
        materials = self.import_recommender.recommend_all(materials)
        console.print(f"  ✅ Analyzed {len(materials)} raw materials")
        return materials

    def run_marketing(self, concepts):
        """Phase 8: Marketing strategy generation."""
        console.print(Panel("[bold cyan]Phase 8: Marketing Strategy (Multi-Agent)[/]"))
        strategies = self.marketing.generate_strategies(concepts)
        generated = sum(1 for s in strategies if s is not None)
        console.print(f"  ✅ Generated {generated} marketing strategies")
        return strategies

    def assemble_briefs(self, concepts, economics_list, materials, strategies):
        """Phase 9: Assemble final product briefs."""
        console.print(Panel("[bold cyan]Phase 9: Assembling Product Briefs[/]"))
        briefs = []
        for i, concept in enumerate(concepts):
            brief = ProductBrief(
                concept=concept,
                unit_economics=economics_list[i] if i < len(economics_list) else None,
                sourcing=materials,
                marketing=strategies[i] if i < len(strategies) else None,
            )
            briefs.append(brief)
        console.print(f"  ✅ Assembled {len(briefs)} product briefs")
        return briefs

    async def run_full_pipeline(
        self,
        category: str,
        max_pages: int = 3,
        max_concepts: int = 10,
    ) -> List[ProductBrief]:
        """Run the complete Project Prism pipeline."""
        console.print(
            Panel(
                f"[bold green]🚀 Project Prism Pipeline — Category: '{category}'[/]\n"
                f"Max pages: {max_pages} | Max concepts: {max_concepts}",
                title="Project Prism",
                border_style="green",
            )
        )

        # Phase 1: Scrape
        scraping_result = await self.run_scraping(category, max_pages)

        # Phase 2: Clean
        cleaned_reviews = self.run_cleaning(scraping_result.reviews)
        if not cleaned_reviews:
            console.print("[bold red]❌ No reviews after cleaning. Aborting.[/]")
            return []

        # Phase 3: NLP
        # Index reviews in RAG before NLP
        self.rag.index_reviews(cleaned_reviews)
        clusters = self.run_nlp(cleaned_reviews)

        # Phase 4: Gap Detection
        trend_keywords = [t.keyword for t in scraping_result.trends]
        opportunities = self.run_gap_detection(
            category, clusters, cleaned_reviews, trend_keywords
        )

        # Phase 5: Concept Generation
        concepts = self.run_concept_generation(
            opportunities, category, max_concepts
        )
        if not concepts:
            console.print("[bold red]❌ No concepts generated. Aborting.[/]")
            return []

        # Phase 6: Unit Economics
        economics_list = self.run_economics(concepts)

        # Phase 7: Sourcing
        materials = self.run_sourcing(scraping_result.suppliers)

        # Phase 8: Marketing
        strategies = self.run_marketing(concepts)

        # Phase 9: Assemble
        briefs = self.assemble_briefs(concepts, economics_list, materials, strategies)

        # Save output
        saved = self.renderer.save(briefs, settings.output_dir, category)
        console.print(
            Panel(
                f"[bold green]✅ Pipeline Complete![/]\n"
                f"Generated {len(briefs)} product briefs\n"
                f"Financially viable: {sum(1 for b in briefs if b.is_financially_viable)}/{len(briefs)}\n"
                f"Saved to: {', '.join(saved)}",
                title="Results",
                border_style="green",
            )
        )

        return briefs


# ──────────────────────────────────────────────
# CLI Commands
# ──────────────────────────────────────────────

@click.group()
def cli():
    """Project Prism — Consumer-to-Product Intelligence Engine"""
    setup_logging()


@cli.command()
@click.option("--category", "-c", default="hair_loss", help="Product category")
@click.option("--max-pages", "-p", default=3, help="Max pages per scraper")
@click.option("--max-concepts", "-n", default=10, help="Max concepts to generate")
def pipeline(category: str, max_pages: int, max_concepts: int):
    """Run the full Project Prism pipeline."""
    pipe = ProjectPrismPipeline()
    asyncio.run(pipe.run_full_pipeline(category, max_pages, max_concepts))


@cli.command()
@click.option("--category", "-c", default="hair_loss", help="Product category")
@click.option("--max-pages", "-p", default=3, help="Max pages per scraper")
def scrape(category: str, max_pages: int):
    """Run only the scraping phase."""
    pipe = ProjectPrismPipeline()
    result = asyncio.run(pipe.run_scraping(category, max_pages))
    console.print(f"Scraping complete: {result.summary()}")


@cli.command()
@click.option("--category", "-c", default="hair_loss", help="Product category")
def analyze(category: str):
    """Run NLP analysis on previously scraped data."""
    console.print("[bold yellow]Analysis requires scraped data. Run 'pipeline' instead.[/]")


@cli.command()
def info():
    """Show current configuration."""
    table = Table(title="Project Prism Configuration")
    table.add_column("Setting", style="bold")
    table.add_column("Value")

    table.add_row("Groq Model", settings.groq.model)
    table.add_row("ChromaDB Path", settings.chroma.persist_dir)
    table.add_row("Default Categories", ", ".join(settings.default_categories))
    table.add_row("Scraping Rate Limit", f"{settings.scraping.rate_limit}s")
    table.add_row("Output Dir", settings.output_dir)
    table.add_row("Log Level", settings.log_level)

    console.print(table)


if __name__ == "__main__":
    cli()
