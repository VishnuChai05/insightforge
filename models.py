"""
Project Prism — Core Data Models

Pydantic models used across the entire pipeline.
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Enums
# ──────────────────────────────────────────────

class MosaicBrand(str, Enum):
    """Mosaic Wellness sub-brands."""
    MAN_MATTERS = "man_matters"
    BE_BODYWISE = "be_bodywise"
    LITTLE_JOYS = "little_joys"
    ROOT_LABS = "root_labs"


class OpportunityType(str, Enum):
    """Type of market opportunity detected."""
    PAIN_POINT = "pain_point"              # Consumer complaints/issues
    INGREDIENT_TREND = "ingredient_trend"  # New ingredient gaining traction
    TECH_INNOVATION = "tech_innovation"    # New formulation/delivery tech
    UNMET_NEED = "unmet_need"              # Gap in market offerings
    COMPETITOR_WEAKNESS = "competitor_weakness"  # Issues with competing products
    EMERGING_CATEGORY = "emerging_category"      # New product category forming


class UrgencyLevel(str, Enum):
    """Urgency level for opportunity action."""
    CRITICAL = "critical"    # Act within 1-2 weeks
    HIGH = "high"            # Act within 1 month
    MEDIUM = "medium"        # Act within 3 months
    LOW = "low"              # Monitor and plan


class DataSource(str, Enum):
    # Social Media
    REDDIT = "reddit"
    YOUTUBE = "youtube"
    
    # Forums & Communities
    QUORA = "quora"
    HEALTHFORUMS = "healthforums"
    
    # Review Platforms
    TRUSTPILOT = "trustpilot"
    MOUTHSHUT = "mouthshut"
    
    # Trends & Analytics
    GOOGLE_TRENDS = "google_trends"
    NEWS = "news"
    
    # B2B / Supplier Platforms
    INDIAMART = "indiamart"
    TRADEINDIA = "tradeindia"
    ALIBABA = "alibaba"


class SentimentLabel(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


# ──────────────────────────────────────────────
# Scraping Layer Models
# ──────────────────────────────────────────────

class ReviewData(BaseModel):
    """A single consumer review scraped from a platform."""

    source: DataSource
    product_name: str = ""
    category: str = ""
    review_text: str
    rating: Optional[float] = None
    reviewer_name: Optional[str] = None
    review_date: Optional[datetime] = None
    verified_purchase: bool = False
    price: Optional[float] = None
    url: Optional[str] = None
    scraped_at: datetime = Field(default_factory=datetime.now)


class RedditPost(BaseModel):
    """A Reddit post or comment."""

    subreddit: str
    title: str = ""
    body: str
    score: int = 0
    num_comments: int = 0
    author: str = ""
    created_at: Optional[datetime] = None
    url: Optional[str] = None
    is_comment: bool = False


class TrendData(BaseModel):
    """Google Trends data for a keyword."""

    keyword: str
    interest_over_time: Dict[str, float] = Field(default_factory=dict)
    related_queries: List[str] = Field(default_factory=list)
    regional_interest: Dict[str, float] = Field(default_factory=dict)
    growth_rate: float = 0.0
    current_interest: float = 0.0  # Latest interest value (0-100)
    is_demo: bool = False  # True when data is simulated due to rate limiting


class SupplierData(BaseModel):
    """Raw material supplier information."""

    source: DataSource
    material_name: str
    supplier_name: str = ""
    price_per_kg: Optional[float] = None
    price_per_litre: Optional[float] = None
    moq: Optional[str] = None
    city: str = ""
    state: str = ""
    country: str = "India"
    certifications: List[str] = Field(default_factory=list)
    lead_time_days: Optional[int] = None
    is_domestic: bool = True
    url: Optional[str] = None


# ──────────────────────────────────────────────
# NLP Layer Models
# ──────────────────────────────────────────────

class SentimentResult(BaseModel):
    """Sentiment analysis result for a piece of text."""

    text: str
    label: SentimentLabel
    score: float = Field(ge=-1.0, le=1.0)
    intensity: float = Field(ge=0.0, le=1.0)


class AspectSentiment(BaseModel):
    """Aspect-based sentiment result."""

    aspect: str
    sentiment: SentimentLabel
    intensity: float = Field(ge=0.0, le=1.0)
    evidence: str = ""


class ComplaintCluster(BaseModel):
    """A cluster of related consumer complaints."""

    cluster_id: int
    topic_label: str
    keywords: List[str] = Field(default_factory=list)
    complaint_count: int = 0
    avg_sentiment_intensity: float = 0.0
    growth_rate: float = 0.0
    representative_texts: List[str] = Field(default_factory=list)
    sources: List[DataSource] = Field(default_factory=list)


# ──────────────────────────────────────────────
# Analysis Layer Models
# ──────────────────────────────────────────────

class CompetitionDensity(BaseModel):
    """Competition density metrics for a product category."""

    category: str
    sku_count: int = 0
    keyword_saturation: float = 0.0
    review_distribution_score: float = 0.0
    density_score: float = 0.0


class OpportunityScore(BaseModel):
    """Market opportunity score for an unmet need."""

    cluster: ComplaintCluster
    competition: CompetitionDensity
    complaint_frequency: float = 0.0
    growth_rate: float = 0.0
    negative_sentiment_intensity: float = 0.0
    competition_density: float = 0.0
    opportunity_score: float = 0.0
    rank: int = 0


# ──────────────────────────────────────────────
# Concept Generation Models
# ──────────────────────────────────────────────

class ProductConcept(BaseModel):
    """A fully generated product concept / blueprint with business details."""

    # Core Product Details
    product_name: str
    target_persona: str
    core_pain_point: str
    formulation_direction: str
    suggested_format: str
    suggested_price_band: str
    competitive_positioning: str
    opportunity_score: float = 0.0
    cited_evidence: List[str] = Field(default_factory=list)
    category: str = ""
    
    # Pricing Strategy
    recommended_mrp: str = ""  # e.g., "₹599"
    introductory_price: str = ""  # e.g., "₹449 (25% launch discount)"
    bundle_pricing: str = ""  # e.g., "₹999 for 2 units"
    competitor_price_comparison: str = ""  # e.g., "20% below Minimalist, on par with Mamaearth"
    
    # Unit Economics Estimate
    estimated_cogs: str = ""  # e.g., "₹150-180 per unit"
    estimated_margin: str = ""  # e.g., "65-70% gross margin"
    
    # Marketing Plan
    launch_strategy: str = ""  # e.g., "Soft launch on website, then Nykaa/Amazon"
    primary_channels: List[str] = Field(default_factory=list)  # ["Instagram", "YouTube", "Influencers"]
    target_influencer_type: str = ""  # e.g., "Micro-influencers in men's grooming (10K-50K followers)"
    initial_campaign_hook: str = ""  # e.g., "60-day challenge with money-back guarantee"
    content_themes: List[str] = Field(default_factory=list)  # Key content angles
    estimated_cac: str = ""  # e.g., "₹250-400 per customer"
    
    # Market Sizing
    target_market_size: str = ""  # e.g., "2.5M men in India facing early hair loss"
    year_1_revenue_potential: str = ""  # e.g., "₹2-5 Cr (10K-25K units)"
    
    # Brand Fit
    recommended_brand: str = ""  # e.g., "Man Matters" or "Be Bodywise"
    brand_fit_rationale: str = ""  # Why this brand


# ──────────────────────────────────────────────
# Unit Economics Models
# ──────────────────────────────────────────────

class COGSBreakdown(BaseModel):
    """Cost of Goods Sold breakdown."""

    ingredient_cost: float = 0.0
    packaging_cost: float = 0.0
    manufacturing_cost: float = 0.0
    logistics_cost: float = 0.0
    platform_fees: float = 0.0
    total_cogs: float = 0.0


class UnitEconomics(BaseModel):
    """Complete unit economics for a product concept."""

    mrp: float
    cogs: COGSBreakdown
    gross_margin: float = 0.0
    contribution_margin: float = 0.0
    estimated_cac_low: float = 0.0
    estimated_cac_high: float = 0.0
    breakeven_roas: float = 0.0
    breakeven_units: int = 0
    first_batch_capital: float = 0.0
    working_capital: float = 0.0
    sensitivity_analysis: Dict[str, float] = Field(default_factory=dict)


# ──────────────────────────────────────────────
# Raw Material Intelligence Models
# ──────────────────────────────────────────────

class MaterialIntelligence(BaseModel):
    """Aggregated intelligence for a raw material."""

    material_name: str
    avg_price_per_kg: Optional[float] = None
    price_range: str = ""
    supplier_count: int = 0
    top_suppliers: List[SupplierData] = Field(default_factory=list)
    availability_score: float = Field(default=0.0, ge=0, le=100)
    domestic_vs_import: str = "domestic"
    recommended_port: Optional[str] = None
    certifications_available: List[str] = Field(default_factory=list)


# ──────────────────────────────────────────────
# Marketing Agent Models
# ──────────────────────────────────────────────

class MarketingStrategy(BaseModel):
    """Complete GTM marketing strategy for a product concept."""

    positioning: str = ""
    value_proposition: str = ""
    differentiation: str = ""
    channel_strategy: str = ""
    channel_mix: Dict[str, str] = Field(default_factory=dict)
    creative_hooks: List[str] = Field(default_factory=list)
    ugc_scripts: List[str] = Field(default_factory=list)
    influencer_clusters: List[str] = Field(default_factory=list)
    seo_keywords: List[str] = Field(default_factory=list)
    seo_roadmap: str = ""


# ──────────────────────────────────────────────
# Final Output Model — Structured Product Brief
# ──────────────────────────────────────────────

class ProductBrief(BaseModel):
    """The complete product brief — output of the full pipeline."""

    concept: ProductConcept
    unit_economics: Optional[UnitEconomics] = None
    sourcing: List[MaterialIntelligence] = Field(default_factory=list)
    marketing: Optional[MarketingStrategy] = None
    generated_at: datetime = Field(default_factory=datetime.now)

    @property
    def is_financially_viable(self) -> bool:
        """PRD target: >65% gross margin."""
        if self.unit_economics:
            return self.unit_economics.gross_margin > 0.65
        return False


# ──────────────────────────────────────────────
# Opportunity Radar Models
# ──────────────────────────────────────────────

class ForumSignal(BaseModel):
    """A single signal detected from forum discussions."""

    source: DataSource
    text: str
    url: Optional[str] = None
    author: str = ""
    score: int = 0  # upvotes/likes
    created_at: Optional[datetime] = None
    signal_type: OpportunityType = OpportunityType.PAIN_POINT
    keywords_matched: List[str] = Field(default_factory=list)
    sentiment_score: float = 0.0  # -1 to 1


class OpportunityAlert(BaseModel):
    """A detected market opportunity that needs attention."""

    id: str = Field(default_factory=lambda: "")
    title: str
    opportunity_type: OpportunityType
    urgency: UrgencyLevel = UrgencyLevel.MEDIUM
    
    # Detection metadata
    detected_at: datetime = Field(default_factory=datetime.now)
    signal_count: int = 0  # Number of supporting signals
    signal_velocity: float = 0.0  # Signals per day (growth rate)
    sources: List[DataSource] = Field(default_factory=list)
    
    # Core insights
    pain_point: str = ""
    consumer_quotes: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    affected_category: str = ""
    
    # Trend metrics
    mention_count_7d: int = 0
    mention_count_30d: int = 0
    sentiment_score: float = 0.0  # avg sentiment (-1 to 1)
    engagement_score: float = 0.0  # avg upvotes/comments


class BrandFit(BaseModel):
    """Analysis of how well an opportunity fits a Mosaic brand."""

    brand: MosaicBrand
    fit_score: float = Field(ge=0.0, le=100.0)  # 0-100
    fit_reasons: List[str] = Field(default_factory=list)
    category_alignment: str = ""  # which brand category it aligns with
    target_audience_match: bool = True
    brand_positioning_match: bool = True


class PricingRecommendation(BaseModel):
    """Pricing recommendation for a product opportunity."""

    suggested_mrp_low: float
    suggested_mrp_high: float
    currency: str = "INR"
    pricing_strategy: str = ""  # penetration, premium, competitive
    competitor_price_range: str = ""
    margin_estimate: float = 0.0  # estimated gross margin %
    rationale: str = ""


class MarketingRecommendation(BaseModel):
    """Marketing strategy recommendation for an opportunity."""

    primary_channel: str = ""  # YouTube, Google Ads, etc.
    secondary_channels: List[str] = Field(default_factory=list)
    target_audience: str = ""
    key_messages: List[str] = Field(default_factory=list)
    content_angles: List[str] = Field(default_factory=list)
    influencer_type: str = ""  # micro, macro, celebrity
    estimated_cac_range: str = ""
    launch_timing: str = ""
    competitive_positioning: str = ""


class ProductSuggestion(BaseModel):
    """Complete product suggestion based on detected opportunity."""

    # Opportunity source
    opportunity: OpportunityAlert
    
    # Product concept
    product_name: str
    product_description: str
    product_format: str  # serum, gummies, shampoo, etc.
    key_ingredients: List[str] = Field(default_factory=list)
    key_benefits: List[str] = Field(default_factory=list)
    differentiators: List[str] = Field(default_factory=list)
    
    # Brand fit
    recommended_brand: MosaicBrand
    brand_fits: List[BrandFit] = Field(default_factory=list)
    brand_category: str = ""  # e.g., mm_hair, bw_face
    
    # Market analysis
    market_size_estimate: str = ""  # e.g., "₹500Cr market"
    growth_potential: str = ""  # high/medium/low
    competition_level: str = ""  # low/medium/high/saturated
    time_to_market: str = ""  # estimated launch timeline
    
    # Pricing
    pricing: PricingRecommendation
    
    # Marketing
    marketing: MarketingRecommendation
    
    # Confidence & priority
    confidence_score: float = Field(ge=0.0, le=100.0)
    priority_rank: int = 0
    
    # Evidence
    supporting_signals: List[ForumSignal] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.now)


class OpportunityRadarReport(BaseModel):
    """Complete opportunity radar report with all suggestions."""

    report_id: str
    generated_at: datetime = Field(default_factory=datetime.now)
    period: str = ""  # e.g., "Last 7 days"
    
    # Summary stats
    total_signals_analyzed: int = 0
    opportunities_detected: int = 0
    high_priority_count: int = 0
    
    # Detailed results
    alerts: List[OpportunityAlert] = Field(default_factory=list)
    suggestions: List[ProductSuggestion] = Field(default_factory=list)
    
    # By brand breakdown
    man_matters_opportunities: int = 0
    bodywise_opportunities: int = 0
    little_joys_opportunities: int = 0
    root_labs_opportunities: int = 0
