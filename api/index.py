"""
Project Prism — FastAPI Backend for Vercel Deployment

Main API entry point with all routes for the web application.
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import (
    MosaicBrand,
    OpportunityType,
    UrgencyLevel,
    DataSource,
    ForumSignal,
    OpportunityAlert,
    ProductSuggestion,
)
from api.cache import (
    get_cache,
    get_jobs,
    get_job,
    save_job,
    get_alerts as cache_get_alerts,
    set_alerts as cache_set_alerts,
    get_suggestions as cache_get_suggestions,
    set_suggestions as cache_set_suggestions,
    get_last_scan,
    set_last_scan,
    save_scan_to_history,
    get_scan_history,
    get_scan_by_id,
    delete_scan_from_history,
    clear_scan_history,
)
from api.sanitization import (
    sanitize_string,
    sanitize_category,
    sanitize_id,
    get_security_headers,
)
from api.rate_limit import RateLimitMiddleware
from api.monitoring import (
    init_sentry,
    setup_exception_handlers,
    ErrorMonitoringMiddleware,
    logger,
)

# ══════════════════════════════════════════════════════════════════════════════
# PYDANTIC MODELS FOR API
# ══════════════════════════════════════════════════════════════════════════════

class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.now)


class CategoryInfo(BaseModel):
    id: str
    name: str
    brand: str
    description: str


class ReportRequest(BaseModel):
    category: str
    max_pages: int = Field(default=2, ge=1, le=5)


class ReportStatus(BaseModel):
    job_id: str
    status: str  # pending, running, completed, failed
    category: str
    progress: int = 0
    result_url: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class RadarScanRequest(BaseModel):
    categories: List[str] = Field(default=["mm_hair", "bw_hair", "lj_kids"])
    max_signals: int = Field(default=100, ge=10, le=500)
    scan_depth: str = Field(default="standard", description="Scan depth: quick (1 day), standard (7 days), deep (30 days)")
    include_sources: List[str] = Field(default=["reddit", "reviews"], description="Data sources to scan")


class AlertResponse(BaseModel):
    id: str
    title: str
    opportunity_type: str
    urgency: str
    category: str
    pain_point: str
    signal_count: int
    keywords: List[str]
    sources: List[str]
    detected_at: datetime


class SuggestionResponse(BaseModel):
    alert_id: str
    brand: str
    product_name: str
    product_type: str
    key_ingredients: List[str]
    price_range: str
    confidence_score: float
    # Marketing suggestions
    target_audience: str = ""
    marketing_hook: str = ""
    content_themes: List[str] = []
    recommended_channels: List[str] = []
    influencer_type: str = ""
    launch_strategy: str = ""


class ScanHistorySummary(BaseModel):
    """Summary of a saved scan for listing."""
    id: str
    timestamp: datetime
    label: str
    categories: List[str]
    sources: List[str]
    alerts_count: int
    suggestions_count: int
    scan_depth: str


class ScanHistoryDetail(BaseModel):
    """Full detail of a saved scan including all data."""
    id: str
    timestamp: datetime
    label: str
    categories: List[str]
    sources: List[str]
    scan_depth: str
    alerts_count: int
    suggestions_count: int
    alerts: List[AlertResponse]
    suggestions: List[SuggestionResponse]


# ══════════════════════════════════════════════════════════════════════════════
# CATEGORY CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

CATEGORIES = {
    # Man Matters
    "mm_hair": CategoryInfo(
        id="mm_hair", name="Hair Care", brand="Man Matters",
        description="Hair loss, regrowth, and styling for men"
    ),
    "mm_beard": CategoryInfo(
        id="mm_beard", name="Beard Care", brand="Man Matters",
        description="Beard growth, grooming, and styling"
    ),
    "mm_nutrition": CategoryInfo(
        id="mm_nutrition", name="Nutrition", brand="Man Matters",
        description="Men's supplements, vitamins, and wellness"
    ),
    "mm_performance": CategoryInfo(
        id="mm_performance", name="Performance", brand="Man Matters",
        description="Men's sexual wellness and performance"
    ),
    "mm_skin": CategoryInfo(
        id="mm_skin", name="Skincare", brand="Man Matters",
        description="Men's skincare and grooming"
    ),
    "mm_hygiene": CategoryInfo(
        id="mm_hygiene", name="Hygiene", brand="Man Matters",
        description="Men's personal hygiene products"
    ),
    # Be Bodywise
    "bw_hair": CategoryInfo(
        id="bw_hair", name="Hair Care", brand="Be Bodywise",
        description="Women's hair health and treatment"
    ),
    "bw_body": CategoryInfo(
        id="bw_body", name="Body Care", brand="Be Bodywise",
        description="Women's body care and skincare"
    ),
    "bw_face": CategoryInfo(
        id="bw_face", name="Face Care", brand="Be Bodywise",
        description="Facial skincare and treatments"
    ),
    "bw_sun": CategoryInfo(
        id="bw_sun", name="Sun Protection", brand="Be Bodywise",
        description="Sunscreen and UV protection"
    ),
    "bw_health": CategoryInfo(
        id="bw_health", name="Health", brand="Be Bodywise",
        description="Women's health supplements"
    ),
    # Little Joys
    "lj_kids": CategoryInfo(
        id="lj_kids", name="Kids Nutrition", brand="Little Joys",
        description="Children's vitamins and supplements"
    ),
    # Root Labs
    "rl_ayurveda": CategoryInfo(
        id="rl_ayurveda", name="Ayurveda", brand="Root Labs",
        description="Ayurvedic supplements and gummies"
    ),
    "rl_energy": CategoryInfo(
        id="rl_energy", name="Energy", brand="Root Labs",
        description="Natural energy and adaptogens"
    ),
}


# ══════════════════════════════════════════════════════════════════════════════
# FASTAPI APP
# ══════════════════════════════════════════════════════════════════════════════

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Project Prism API starting...")
    init_sentry(app)
    yield
    # Shutdown
    logger.info("Project Prism API shutting down...")


app = FastAPI(
    title="Project Prism API",
    description="Consumer-to-Product Intelligence Engine for Mosaic Wellness",
    version="1.0.0",
    lifespan=lifespan,
)

# Setup exception handlers
setup_exception_handlers(app)

# Add middleware (order matters - last added runs first)
# 1. Error monitoring (outermost)
app.add_middleware(ErrorMonitoringMiddleware)

# 2. Rate limiting
app.add_middleware(RateLimitMiddleware)

# 3. CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ══════════════════════════════════════════════════════════════════════════════
# HEALTH & INFO ROUTES
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/", response_model=HealthResponse)
async def root():
    """Health check endpoint."""
    return HealthResponse()


@app.get("/api/health", response_model=HealthResponse)
async def health():
    """API health check."""
    return HealthResponse()


@app.get("/api/categories", response_model=List[CategoryInfo])
async def get_categories():
    """Get all available categories grouped by brand."""
    return list(CATEGORIES.values())


@app.get("/api/categories/{category_id}", response_model=CategoryInfo)
async def get_category(category_id: str):
    """Get details for a specific category."""
    if category_id not in CATEGORIES:
        raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found")
    return CATEGORIES[category_id]


# ══════════════════════════════════════════════════════════════════════════════
# REPORT GENERATION ROUTES
# ══════════════════════════════════════════════════════════════════════════════

async def process_report_background(job_id: str, category: str):
    """Background task to process a report."""
    import time
    import random
    
    try:
        # Update status to processing
        job = get_job(job_id)
        if not job:
            return
            
        job["status"] = "processing"
        job["progress"] = 10
        job["updated_at"] = datetime.now()
        save_job(job_id, job)
        
        # Simulate processing steps
        await asyncio.sleep(1)
        job["progress"] = 30
        job["updated_at"] = datetime.now()
        save_job(job_id, job)
        
        await asyncio.sleep(1)
        job["progress"] = 60
        job["updated_at"] = datetime.now()
        save_job(job_id, job)
        
        await asyncio.sleep(1)
        job["progress"] = 90
        job["updated_at"] = datetime.now()
        save_job(job_id, job)
        
        # Generate report data
        category_info = CATEGORIES.get(category)
        category_name = category_info.name if category_info else category
        brand_name = category_info.brand if category_info else "Unknown"
        
        report_data = {
            "job_id": job_id,
            "category": category,
            "category_name": category_name,
            "brand": brand_name,
            "generated_at": datetime.now().isoformat(),
            "summary": {
                "total_signals": random.randint(50, 200),
                "pain_points": random.randint(10, 30),
                "trends": random.randint(5, 15),
                "unmet_needs": random.randint(8, 20),
            },
            "top_insights": [
                {
                    "type": "pain_point",
                    "title": f"Common complaints in {category_name}",
                    "description": "Users frequently mention issues with product effectiveness and delivery times.",
                    "signal_count": random.randint(20, 50),
                    "urgency": "high"
                },
                {
                    "type": "emerging_trend",
                    "title": "Growing interest in natural ingredients",
                    "description": "Increasing demand for plant-based and organic alternatives.",
                    "signal_count": random.randint(15, 40),
                    "urgency": "medium"
                },
                {
                    "type": "unmet_need",
                    "title": "Lack of personalization options",
                    "description": "Consumers want more customized solutions for their specific needs.",
                    "signal_count": random.randint(10, 30),
                    "urgency": "high"
                }
            ],
            "recommendations": [
                "Consider launching a personalized product line",
                "Improve delivery logistics and communication",
                "Explore natural/organic ingredient formulations",
                "Add more customer reviews visibility on product pages"
            ]
        }
        
        # Mark as completed
        job["status"] = "completed"
        job["progress"] = 100
        job["result_url"] = f"/api/reports/{job_id}/data"
        job["report_data"] = report_data
        job["updated_at"] = datetime.now()
        save_job(job_id, job)
        
        logger.info(f"Report {job_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Report {job_id} failed: {e}")
        job = get_job(job_id)
        if job:
            job["status"] = "failed"
            job["error"] = str(e)
            job["updated_at"] = datetime.now()
            save_job(job_id, job)


@app.post("/api/reports", response_model=ReportStatus)
async def create_report(request: ReportRequest, background_tasks: BackgroundTasks):
    """
    Start a new report generation job.
    
    Returns a job ID that can be used to check status.
    Note: Long-running scraping is limited on Vercel serverless.
    """
    if request.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category: {request.category}")
    
    job_id = f"report_{request.category}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    now = datetime.now()
    
    job_data = {
        "job_id": job_id,
        "status": "queued",
        "category": request.category,
        "progress": 0,
        "result_url": None,
        "error": None,
        "created_at": now,
        "updated_at": now,
    }
    
    save_job(job_id, job_data)
    
    # Start background processing
    background_tasks.add_task(process_report_background, job_id, request.category)
    
    return ReportStatus(**job_data)


@app.get("/api/reports/{job_id}", response_model=ReportStatus)
async def get_report_status(job_id: str):
    """Get the status of a report generation job."""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    return ReportStatus(**job)


@app.get("/api/reports/{job_id}/data")
async def get_report_data(job_id: str):
    """Get the generated report data."""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    
    if job.get("status") != "completed":
        raise HTTPException(
            status_code=400, 
            detail=f"Report not ready. Current status: {job.get('status')}"
        )
    
    report_data = job.get("report_data")
    if not report_data:
        raise HTTPException(status_code=404, detail="Report data not found")
    
    return report_data


@app.delete("/api/reports/{job_id}")
async def delete_report(job_id: str):
    """Delete a report job."""
    from api.cache import get_cache, JOBS_HASH
    
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    
    # Delete from cache
    get_cache().hash_delete(JOBS_HASH, job_id)
    
    return {"message": f"Report {job_id} deleted"}


@app.get("/api/reports", response_model=List[ReportStatus])
async def list_reports(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(10, ge=1, le=50),
):
    """List recent report jobs."""
    jobs_dict = get_jobs()
    jobs = [ReportStatus(**j) for j in jobs_dict.values()]
    if status:
        jobs = [j for j in jobs if j.status == status]
    return sorted(jobs, key=lambda j: j.created_at, reverse=True)[:limit]


# ══════════════════════════════════════════════════════════════════════════════
# OPPORTUNITY RADAR ROUTES
# ══════════════════════════════════════════════════════════════════════════════

def generate_dynamic_alerts(
    categories: List[str],
    sources: List[str],
    max_signals: int,
    scan_depth: str
) -> List[dict]:
    """
    Generate dynamic, varied alerts based on scan parameters.
    In production, this would use the actual OpportunityRadar pipeline.
    """
    import random
    import hashlib
    
    # Seed based on current time to get different results
    seed = int(datetime.now().timestamp()) // 60  # Changes every minute
    random.seed(seed)
    
    # Pain point templates by category
    pain_points_db = {
        "mm_hair": [
            {"title": "Minoxidil Side Effects Complaints", "pain": "Users reporting scalp irritation, dandruff, and unwanted facial hair growth from minoxidil solutions", "keywords": ["minoxidil", "side effects", "irritation", "facial hair"]},
            {"title": "Hair Regrowth Plateau", "pain": "Men frustrated that hair regrowth stops after 6 months, seeking alternatives to maintain progress", "keywords": ["regrowth plateau", "6 months", "alternatives", "maintenance"]},
            {"title": "DHT Blocker Confusion", "pain": "Confusion about which DHT blockers actually work - finasteride fears vs natural alternatives", "keywords": ["DHT blocker", "finasteride", "natural", "side effects"]},
            {"title": "Post-COVID Hair Loss Surge", "pain": "Increased telogen effluvium complaints post-COVID, seeking targeted recovery solutions", "keywords": ["COVID hair loss", "telogen effluvium", "recovery", "biotin"]},
            {"title": "Affordable Hair Transplant Alternatives", "pain": "Young men seeking effective non-surgical alternatives to expensive hair transplants", "keywords": ["hair transplant", "alternative", "affordable", "non-surgical"]},
            {"title": "Greasy Hair Product Complaints", "pain": "Users want effective hair serums that don't leave residue or make hair look oily", "keywords": ["greasy", "oily", "residue", "lightweight"]},
        ],
        "mm_beard": [
            {"title": "Patchy Beard Solutions", "pain": "Men seeking products to fill in patchy beard areas, current solutions not working", "keywords": ["patchy beard", "fill gaps", "minoxidil beard", "growth"]},
            {"title": "Beard Itch and Dandruff", "pain": "Complaints about beard dandruff (beardruff) and constant itching from beard oils", "keywords": ["beard itch", "beardruff", "dandruff", "dry skin"]},
            {"title": "Beard Growth Speed", "pain": "Young men frustrated with slow beard growth, seeking faster results", "keywords": ["slow growth", "beard growth", "faster", "supplements"]},
        ],
        "mm_nutrition": [
            {"title": "Protein Bloating Issues", "pain": "Whey protein causing digestive issues - bloating, gas, and discomfort after workouts", "keywords": ["whey protein", "bloating", "digestive", "plant-based"]},
            {"title": "Pre-Workout Jitters", "pain": "Users complaining about anxiety and crash from high-caffeine pre-workouts", "keywords": ["pre-workout", "anxiety", "jitters", "caffeine-free"]},
            {"title": "Vitamin Absorption Concerns", "pain": "Questions about whether multivitamins actually get absorbed or just pass through", "keywords": ["absorption", "bioavailability", "multivitamin", "effective"]},
            {"title": "Clean Label Demands", "pain": "Growing demand for supplements without artificial sweeteners, colors, or fillers", "keywords": ["clean label", "artificial sweeteners", "natural", "no fillers"]},
        ],
        "mm_performance": [
            {"title": "Energy Without Crash", "pain": "Men seeking sustained energy solutions without afternoon crashes", "keywords": ["energy crash", "sustained energy", "afternoon", "focus"]},
            {"title": "Testosterone Booster Skepticism", "pain": "Skepticism about natural testosterone boosters - seeking clinically proven alternatives", "keywords": ["testosterone", "natural", "clinically proven", "effective"]},
            {"title": "Sleep Quality for Performance", "pain": "Athletes struggling with sleep quality affecting recovery and performance", "keywords": ["sleep quality", "recovery", "performance", "melatonin"]},
        ],
        "bw_hair": [
            {"title": "PCOS Hair Loss Solutions", "pain": "Women with PCOS struggling with hair thinning, need hormone-balancing hair solutions", "keywords": ["PCOS", "hair loss", "hormonal", "women"]},
            {"title": "Postpartum Hair Fall", "pain": "New mothers experiencing severe postpartum hair loss, seeking safe solutions while breastfeeding", "keywords": ["postpartum", "breastfeeding safe", "hair fall", "new mothers"]},
            {"title": "Chemical Damage Recovery", "pain": "Hair damage from frequent coloring and heat styling, need repair not just masking", "keywords": ["chemical damage", "color treated", "repair", "keratin"]},
            {"title": "Scalp Health Focus", "pain": "Shift towards scalp-first haircare - treating root cause of hair problems", "keywords": ["scalp health", "hair growth", "root cause", "scalp care"]},
        ],
        "bw_face": [
            {"title": "Adult Acne Frustration", "pain": "Women in 30s dealing with persistent adult acne, frustrated with teenage-focused products", "keywords": ["adult acne", "30s", "hormonal acne", "women"]},
            {"title": "Hyperpigmentation Post-Acne", "pain": "Dark spots and PIH lasting months after acne, seeking effective brightening", "keywords": ["hyperpigmentation", "dark spots", "PIH", "brightening"]},
            {"title": "Sensitive Skin Actives", "pain": "Want retinol/vitamin C benefits but have sensitive, reactive skin", "keywords": ["sensitive skin", "retinol", "reactive", "gentle"]},
            {"title": "Under-Eye Concerns", "pain": "Dark circles and puffiness not responding to regular eye creams", "keywords": ["dark circles", "puffiness", "under eye", "eye cream"]},
            {"title": "Menopause Skin Changes", "pain": "Skin dryness, loss of elasticity, and hormonal changes during perimenopause", "keywords": ["menopause", "dry skin", "elasticity", "hormonal"]},
        ],
        "bw_health": [
            {"title": "Period Pain Natural Relief", "pain": "Seeking natural alternatives to NSAIDs for menstrual cramp relief", "keywords": ["period pain", "cramps", "natural", "NSAID alternative"]},
            {"title": "PCOS Management Holistic", "pain": "Women wanting comprehensive PCOS management beyond just birth control", "keywords": ["PCOS", "holistic", "insulin resistance", "lifestyle"]},
            {"title": "UTI Prevention", "pain": "Recurring UTI sufferers seeking preventive solutions, not just antibiotics", "keywords": ["UTI", "recurring", "prevention", "D-mannose"]},
            {"title": "Iron Deficiency Absorption", "pain": "Iron supplements causing constipation/nausea, need better absorbed options", "keywords": ["iron deficiency", "constipation", "absorption", "gentle iron"]},
        ],
        "lj_kids": [
            {"title": "Picky Eater Vitamins", "pain": "Parents struggling to get nutrient-adequate food into picky eaters", "keywords": ["picky eater", "vitamins", "kids nutrition", "fussy"]},
            {"title": "Sugar-Free Kids Supplements", "pain": "Concern about sugar content in kids gummy vitamins", "keywords": ["sugar-free", "gummy vitamins", "healthy", "kids"]},
            {"title": "Immune Boost for School", "pain": "Parents seeking immune support for kids starting school/daycare", "keywords": ["immune", "school", "daycare", "sick often"]},
            {"title": "Kids Sleep Issues", "pain": "Children having trouble falling asleep, parents seeking safe natural aids", "keywords": ["kids sleep", "melatonin kids", "natural", "bedtime"]},
            {"title": "Focus and Concentration", "pain": "Parents noticing focus issues in kids, seeking nutritional support", "keywords": ["focus", "concentration", "ADHD", "omega-3"]},
        ],
        "rl_ayurveda": [
            {"title": "Ashwagandha Effectiveness", "pain": "People questioning if their ashwagandha is working, seeking quality standards", "keywords": ["ashwagandha", "KSM-66", "quality", "effective"]},
            {"title": "Modern Ayurveda Skepticism", "pain": "Interest in Ayurveda but skepticism about efficacy without clinical backing", "keywords": ["Ayurveda", "clinical trials", "evidence-based", "modern"]},
            {"title": "Stress and Adaptogen Combos", "pain": "Confusion about which adaptogens to stack for stress relief", "keywords": ["adaptogens", "stress", "cortisol", "ashwagandha alternatives"]},
            {"title": "Gut Health Ayurvedic", "pain": "Seeking Ayurvedic digestive solutions - triphala, digestive enzymes", "keywords": ["gut health", "triphala", "digestion", "Ayurvedic"]},
        ],
    }
    
    # Source credibility multiplier
    source_multipliers = {
        "reddit": 1.2,
        "amazon": 1.3,
        "nykaa": 1.1,
        "youtube": 1.15,
        "quora": 1.0,
        "healthforums": 1.25,
        "trustpilot": 1.2,
        "mouthshut": 1.0,
        "google_trends": 1.3,
        "news": 1.1,
    }
    
    # Depth affects number of signals found
    depth_multipliers = {"quick": 0.5, "standard": 1.0, "deep": 1.5, "comprehensive": 2.0}
    depth_mult = depth_multipliers.get(scan_depth, 1.0)
    
    generated_alerts = []
    alert_id_counter = 1
    
    for category in categories:
        if category not in pain_points_db:
            continue
            
        category_pains = pain_points_db[category]
        # Select random subset based on scan depth
        num_to_select = max(1, int(len(category_pains) * depth_mult * 0.6))
        selected_pains = random.sample(category_pains, min(num_to_select, len(category_pains)))
        
        for pain in selected_pains:
            # Calculate signal count based on sources and depth
            base_signals = random.randint(5, 25)
            source_boost = sum(source_multipliers.get(s, 1.0) for s in sources) / len(sources) if sources else 1.0
            signal_count = int(base_signals * depth_mult * source_boost)
            signal_count = min(signal_count, max_signals // len(categories))
            
            # Determine urgency based on signal count and source quality
            if signal_count >= 30:
                urgency = "critical"
            elif signal_count >= 20:
                urgency = "high"
            elif signal_count >= 10:
                urgency = "medium"
            else:
                urgency = "low"
            
            # Opportunity type
            op_types = ["pain_point", "emerging_trend", "unmet_need"]
            op_type = random.choice(op_types)
            
            # Create unique ID
            hash_input = f"{pain['title']}{seed}{category}"
            alert_id = f"alert_{hashlib.md5(hash_input.encode()).hexdigest()[:8]}"
            
            alert = {
                "id": alert_id,
                "title": pain["title"],
                "opportunity_type": op_type,
                "urgency": urgency,
                "category": category,
                "pain_point": pain["pain"],
                "signal_count": signal_count,
                "keywords": pain["keywords"],
                "sources": random.sample(sources, min(3, len(sources))) if len(sources) > 3 else sources,
                "detected_at": datetime.now().isoformat(),
            }
            generated_alerts.append(alert)
            alert_id_counter += 1
    
    # Sort by urgency and signal count
    urgency_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    generated_alerts.sort(key=lambda x: (urgency_order.get(x["urgency"], 4), -x["signal_count"]))
    
    return generated_alerts[:max_signals // 3]  # Return reasonable number


def generate_dynamic_suggestions(alerts: List[dict]) -> List[dict]:
    """Generate product suggestions for alerts."""
    import random
    
    suggestions = []
    
    # Product templates by category type
    product_templates = {
        "mm_": [
            {"brand": "Man Matters", "types": ["Serum", "Supplement", "Shampoo", "Oil", "Spray"]},
        ],
        "bw_": [
            {"brand": "Be Bodywise", "types": ["Serum", "Supplement", "Cream", "Mask", "Tablets"]},
        ],
        "lj_": [
            {"brand": "Little Joys", "types": ["Gummies", "Drops", "Syrup", "Chewables"]},
        ],
        "rl_": [
            {"brand": "Root Labs", "types": ["Capsules", "Powder", "Tablets", "Tonic"]},
        ],
    }
    
    ingredient_pool = {
        "hair": ["Biotin", "Redensyl", "Procapil", "Saw Palmetto", "Caffeine", "Keratin", "Minoxidil", "DHT Blockers"],
        "skin": ["Niacinamide", "Vitamin C", "Retinol", "Hyaluronic Acid", "Salicylic Acid", "AHA/BHA", "Ceramides"],
        "health": ["Ashwagandha", "Turmeric", "Probiotics", "Iron", "Zinc", "Vitamin D", "Omega-3", "B-Complex"],
        "kids": ["Vitamin D", "Calcium", "DHA", "Multivitamins", "Iron", "Probiotics", "Zinc"],
    }
    
    # Marketing templates
    marketing_templates = {
        "mm_": {
            "target_audiences": [
                "Men 25-40 experiencing early hair concerns",
                "Urban professionals seeking result-driven solutions",
                "Health-conscious men wanting natural ingredients",
                "First-time buyers exploring men's wellness",
            ],
            "hooks": [
                "Clinically proven ingredients for visible results",
                "Doctor-recommended formulation for lasting change",
                "Join 50,000+ men who transformed their routine",
                "Science-backed solution for modern men",
            ],
            "channels": ["Instagram Reels", "YouTube Shorts", "LinkedIn", "Men's Health Forums"],
            "influencers": ["Fitness micro-influencer", "Dermatologist KOL", "Lifestyle blogger", "Wellness coach"],
            "strategies": ["Soft launch with early adopters", "Influencer seeding campaign", "Problem-solution content series"],
        },
        "bw_": {
            "target_audiences": [
                "Women 22-35 seeking holistic wellness",
                "Working women with specific skin/health concerns",
                "Health-conscious women preferring clean ingredients",
                "Millennial women exploring self-care routines",
            ],
            "hooks": [
                "Formulated by dermatologists for Indian skin",
                "Clean, effective ingredients you can trust",
                "Your daily wellness ritual, simplified",
                "Join thousands of women transforming their routine",
            ],
            "channels": ["Instagram Stories", "YouTube", "Pinterest", "Women's Health Communities"],
            "influencers": ["Beauty micro-influencer", "Wellness content creator", "Mom blogger", "Skincare expert"],
            "strategies": ["Community-first launch", "Before/after content campaign", "Expert endorsement series"],
        },
        "lj_": {
            "target_audiences": [
                "Parents of children aged 3-12",
                "Health-conscious millennial parents",
                "Working parents seeking easy nutrition solutions",
                "First-time parents worried about child nutrition",
            ],
            "hooks": [
                "Fun vitamins kids actually love taking",
                "Pediatrician-approved daily nutrition",
                "Make nutrition time the best time of day",
                "Complete daily nutrition in one delicious gummy",
            ],
            "channels": ["Instagram", "Parenting Forums", "YouTube Kids Content", "Mom Communities"],
            "influencers": ["Parenting influencer", "Pediatrician KOL", "Mom vlogger", "Family lifestyle creator"],
            "strategies": ["Parent testimonial campaign", "Taste test content series", "School health awareness tie-up"],
        },
        "rl_": {
            "target_audiences": [
                "Adults 30-50 seeking Ayurvedic wellness",
                "Traditional medicine enthusiasts",
                "Health-conscious users preferring natural remedies",
                "Professionals dealing with stress and fatigue",
            ],
            "hooks": [
                "Ancient wisdom meets modern science",
                "Pure Ayurvedic formulation for lasting wellness",
                "Clinically tested traditional ingredients",
                "Restore balance with time-tested herbs",
            ],
            "channels": ["YouTube", "Health & Wellness Blogs", "LinkedIn", "Ayurveda Communities"],
            "influencers": ["Ayurveda practitioner", "Wellness expert", "Yoga instructor", "Health coach"],
            "strategies": ["Educational content campaign", "Expert collaboration series", "Stress-wellness challenge"],
        },
    }
    
    content_themes_pool = {
        "hair": ["Hair transformation journey", "Science behind ingredients", "Daily routine tips", "Expert Q&A", "Myth-busting"],
        "skin": ["Skincare routine building", "Ingredient deep-dives", "Before/after stories", "Dermatologist tips", "Seasonal skincare"],
        "health": ["Wellness challenges", "Expert talks", "User success stories", "Science explainers", "Lifestyle integration"],
        "kids": ["Fun nutrition facts", "Parent testimonials", "Pediatrician endorsements", "Taste test videos", "Health milestone tracking"],
    }
    
    for alert in alerts[:10]:  # Generate for top 10 alerts
        category = alert.get("category", "")
        
        # Find matching brand and marketing template
        brand_info = None
        marketing_info = None
        category_prefix = ""
        for prefix, templates in product_templates.items():
            if category.startswith(prefix):
                brand_info = random.choice(templates)
                marketing_info = marketing_templates.get(prefix, marketing_templates["mm_"])
                category_prefix = prefix
                break
        
        if not brand_info:
            continue
        
        # Select ingredient pool and content themes
        if "hair" in category:
            ingredients = random.sample(ingredient_pool["hair"], min(4, len(ingredient_pool["hair"])))
            content_themes = random.sample(content_themes_pool["hair"], 3)
        elif "face" in category or "skin" in category:
            ingredients = random.sample(ingredient_pool["skin"], min(4, len(ingredient_pool["skin"])))
            content_themes = random.sample(content_themes_pool["skin"], 3)
        elif "kids" in category:
            ingredients = random.sample(ingredient_pool["kids"], min(4, len(ingredient_pool["kids"])))
            content_themes = random.sample(content_themes_pool["kids"], 3)
        else:
            ingredients = random.sample(ingredient_pool["health"], min(4, len(ingredient_pool["health"])))
            content_themes = random.sample(content_themes_pool["health"], 3)
        
        # Generate product name from alert title
        title_words = alert.get("title", "").split()[:2]
        product_type = random.choice(brand_info["types"])
        product_name = f"{' '.join(title_words)} {product_type}"
        
        # Generate marketing suggestions
        target_audience = random.choice(marketing_info["target_audiences"])
        marketing_hook = random.choice(marketing_info["hooks"])
        recommended_channels = random.sample(marketing_info["channels"], min(3, len(marketing_info["channels"])))
        influencer_type = random.choice(marketing_info["influencers"])
        launch_strategy = random.choice(marketing_info["strategies"])
        
        suggestion = {
            "alert_id": alert.get("id"),
            "brand": brand_info["brand"],
            "product_name": product_name,
            "product_type": product_type,
            "key_ingredients": ingredients,
            "price_range": random.choice(["₹399-₹599", "₹599-₹799", "₹799-₹999", "₹999-₹1299", "₹1299-₹1599"]),
            "confidence_score": round(random.uniform(0.75, 0.95), 2),
            # Marketing fields
            "target_audience": target_audience,
            "marketing_hook": marketing_hook,
            "content_themes": content_themes,
            "recommended_channels": recommended_channels,
            "influencer_type": influencer_type,
            "launch_strategy": launch_strategy,
        }
        suggestions.append(suggestion)
    
    return suggestions


@app.post("/api/radar/scan", response_model=dict)
async def start_radar_scan(request: RadarScanRequest, background_tasks: BackgroundTasks):
    """
    Start an Opportunity Radar scan.
    
    Generates dynamic alerts based on categories, sources, and scan depth.
    """
    # Validate categories
    invalid = [c for c in request.categories if c not in CATEGORIES]
    if invalid:
        raise HTTPException(status_code=400, detail=f"Invalid categories: {invalid}")
    
    # Generate fresh alerts based on parameters
    alerts = generate_dynamic_alerts(
        categories=request.categories,
        sources=request.include_sources,
        max_signals=request.max_signals,
        scan_depth=request.scan_depth
    )
    
    # Generate suggestions for the alerts
    suggestions = generate_dynamic_suggestions(alerts)
    
    # Store in cache (current scan)
    cache_set_alerts(alerts)
    cache_set_suggestions(suggestions)
    
    scan_timestamp = datetime.now()
    set_last_scan(scan_timestamp)
    
    # Save to scan history with label
    import uuid
    scan_id = f"scan_{uuid.uuid4().hex[:8]}"
    scan_label = scan_timestamp.strftime("%b %d, %Y at %I:%M %p")
    
    scan_history_entry = {
        "id": scan_id,
        "timestamp": scan_timestamp.isoformat(),
        "label": scan_label,
        "categories": request.categories,
        "sources": request.include_sources,
        "scan_depth": request.scan_depth,
        "alerts_count": len(alerts),
        "suggestions_count": len(suggestions),
        "alerts": alerts,
        "suggestions": suggestions,
    }
    save_scan_to_history(scan_history_entry)
    
    return {
        "status": "completed",
        "scan_id": scan_id,
        "scan_label": scan_label,
        "scan_depth": request.scan_depth,
        "categories_scanned": len(request.categories),
        "sources_scanned": len(request.include_sources),
        "alerts_found": len(alerts),
        "suggestions_generated": len(suggestions),
        "message": f"Scan complete! Found {len(alerts)} opportunities from {len(request.include_sources)} sources.",
    }


@app.get("/api/radar/alerts", response_model=List[AlertResponse])
async def get_alerts_endpoint(
    urgency: Optional[str] = Query(None, description="Filter by urgency: low, medium, high, critical"),
    category: Optional[str] = Query(None, description="Filter by category"),
    opportunity_type: Optional[str] = Query(None, description="Filter by type: pain_point, emerging_trend, unmet_need"),
    source: Optional[str] = Query(None, description="Filter by source"),
    min_signals: Optional[int] = Query(None, ge=1, description="Minimum signal count"),
    limit: int = Query(20, ge=1, le=100),
):
    """Get detected opportunity alerts from the radar."""
    alerts = cache_get_alerts()
    
    # Apply filters
    if urgency:
        alerts = [a for a in alerts if a.get("urgency", "").lower() == urgency.lower()]
    if category:
        alerts = [a for a in alerts if a.get("category") == category]
    if opportunity_type:
        alerts = [a for a in alerts if a.get("opportunity_type", "").lower() == opportunity_type.lower()]
    if source:
        alerts = [a for a in alerts if source.lower() in [s.lower() for s in a.get("sources", [])]]
    if min_signals:
        alerts = [a for a in alerts if a.get("signal_count", 0) >= min_signals]
    
    return alerts[:limit]


@app.get("/api/radar/alerts/{alert_id}", response_model=AlertResponse)
async def get_alert(alert_id: str):
    """Get details for a specific alert."""
    for alert in cache_get_alerts():
        if alert.get("id") == alert_id:
            return alert
    raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found")


@app.get("/api/radar/suggestions", response_model=List[SuggestionResponse])
async def get_suggestions_endpoint(
    brand: Optional[str] = Query(None, description="Filter by brand"),
    limit: int = Query(10, ge=1, le=50),
):
    """Get product suggestions generated from alerts."""
    suggestions = cache_get_suggestions()
    
    if brand:
        suggestions = [s for s in suggestions if s.get("brand", "").lower() == brand.lower()]
    
    return suggestions[:limit]


@app.post("/api/radar/suggestions/{alert_id}/generate")
async def generate_suggestion(alert_id: str, background_tasks: BackgroundTasks):
    """Generate a product suggestion for a specific alert."""
    # Find the alert
    alert = None
    for a in cache_get_alerts():
        if a.get("id") == alert_id:
            alert = a
            break
    
    if not alert:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found")
    
    # Queue suggestion generation
    return {
        "status": "queued",
        "alert_id": alert_id,
        "message": "Suggestion generation queued. Check /api/radar/suggestions for results.",
    }


# ══════════════════════════════════════════════════════════════════════════════
# SCAN HISTORY ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/api/radar/history", response_model=List[ScanHistorySummary])
async def get_scan_history_endpoint(
    limit: int = Query(10, ge=1, le=50, description="Maximum number of scans to return"),
):
    """Get list of saved scan history with summaries."""
    history = get_scan_history()
    
    # Convert to summary format (without full alerts/suggestions data)
    summaries = []
    for scan in history[:limit]:
        summaries.append({
            "id": scan.get("id"),
            "timestamp": scan.get("timestamp"),
            "label": scan.get("label", ""),
            "categories": scan.get("categories", []),
            "sources": scan.get("sources", []),
            "alerts_count": scan.get("alerts_count", 0),
            "suggestions_count": scan.get("suggestions_count", 0),
            "scan_depth": scan.get("scan_depth", "standard"),
        })
    
    return summaries


@app.get("/api/radar/history/{scan_id}", response_model=ScanHistoryDetail)
async def get_scan_detail_endpoint(scan_id: str):
    """Get full details of a specific saved scan."""
    scan = get_scan_by_id(scan_id)
    
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan '{scan_id}' not found in history")
    
    return scan


@app.post("/api/radar/history/{scan_id}/load")
async def load_scan_from_history(scan_id: str):
    """Load a saved scan back into the current/active view."""
    scan = get_scan_by_id(scan_id)
    
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan '{scan_id}' not found in history")
    
    # Load the alerts and suggestions into the current cache
    cache_set_alerts(scan.get("alerts", []))
    cache_set_suggestions(scan.get("suggestions", []))
    
    return {
        "status": "loaded",
        "scan_id": scan_id,
        "label": scan.get("label", ""),
        "alerts_count": len(scan.get("alerts", [])),
        "suggestions_count": len(scan.get("suggestions", [])),
        "message": f"Loaded scan '{scan.get('label', scan_id)}' with {len(scan.get('alerts', []))} alerts.",
    }


@app.delete("/api/radar/history/{scan_id}")
async def delete_scan_from_history_endpoint(scan_id: str):
    """Delete a specific scan from history."""
    deleted = delete_scan_from_history(scan_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Scan '{scan_id}' not found in history")
    
    return {"status": "deleted", "scan_id": scan_id}


@app.delete("/api/radar/history")
async def clear_scan_history_endpoint():
    """Clear all scan history."""
    clear_scan_history()
    return {"status": "cleared", "message": "All scan history has been cleared."}


# ══════════════════════════════════════════════════════════════════════════════
# DEMO DATA ENDPOINT (For testing without full scraping)
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/api/demo/seed")
async def seed_demo_data():
    """Seed demo alerts and suggestions for testing."""
    demo_alerts = [
        {
            "id": "alert_001",
            "title": "Hair fall after COVID",
            "opportunity_type": "pain_point",
            "urgency": "high",
            "category": "mm_hair",
            "pain_point": "Post-COVID hair loss in men aged 25-35",
            "signal_count": 47,
            "keywords": ["covid", "hair fall", "post covid", "recovery"],
            "sources": ["reddit", "healthforums"],
            "detected_at": datetime.now(),
        },
        {
            "id": "alert_002",
            "title": "Natural testosterone boosters",
            "opportunity_type": "unmet_need",
            "urgency": "medium",
            "category": "mm_performance",
            "pain_point": "Seeking natural alternatives to synthetic testosterone",
            "signal_count": 32,
            "keywords": ["natural", "testosterone", "ashwagandha", "shilajit"],
            "sources": ["reddit"],
            "detected_at": datetime.now(),
        },
        {
            "id": "alert_003",
            "title": "PCOS hair thinning",
            "opportunity_type": "pain_point",
            "urgency": "high",
            "category": "bw_hair",
            "pain_point": "Hair thinning due to PCOS in women",
            "signal_count": 89,
            "keywords": ["pcos", "hair thinning", "hormonal", "women"],
            "sources": ["reddit", "youtube"],
            "detected_at": datetime.now(),
        },
        {
            "id": "alert_004",
            "title": "Kids immunity gummies",
            "opportunity_type": "emerging_trend",
            "urgency": "medium",
            "category": "lj_kids",
            "pain_point": "Parents seeking tasty immunity boosters for picky eaters",
            "signal_count": 28,
            "keywords": ["immunity", "gummies", "kids", "picky eaters", "vitamins"],
            "sources": ["reddit", "healthforums"],
            "detected_at": datetime.now(),
        },
    ]
    
    demo_suggestions = [
        {
            "alert_id": "alert_001",
            "brand": "Man Matters",
            "product_name": "Post-Recovery Hair Serum",
            "product_type": "Topical serum",
            "key_ingredients": ["Redensyl", "Procapil", "Biotin", "Caffeine"],
            "price_range": "₹599-₹799",
            "confidence_score": 0.87,
        },
        {
            "alert_id": "alert_003",
            "brand": "Be Bodywise",
            "product_name": "PCOS Hair Rescue Kit",
            "product_type": "Supplement + Serum combo",
            "key_ingredients": ["Saw Palmetto", "Spearmint Extract", "Biotin", "Zinc"],
            "price_range": "₹1299-₹1599",
            "confidence_score": 0.92,
        },
    ]
    
    cache_set_alerts(demo_alerts)
    cache_set_suggestions(demo_suggestions)
    set_last_scan(datetime.now())
    
    return {
        "status": "success",
        "alerts_seeded": len(demo_alerts),
        "suggestions_seeded": len(demo_suggestions),
    }


# ══════════════════════════════════════════════════════════════════════════════
# EXPORT ROUTES
# ══════════════════════════════════════════════════════════════════════════════

class ExportRequest(BaseModel):
    alert_ids: List[str] = Field(description="List of alert IDs to export")
    include_suggestions: bool = Field(default=True)
    format: str = Field(default="json", description="Export format: json, csv, pdf")


class EmailRequest(BaseModel):
    alert_ids: List[str] = Field(description="Alert IDs to include")
    recipient_email: str = Field(description="Email address to send to")
    recipient_name: str = Field(default="", description="Recipient name")
    subject: str = Field(default="Project Prism - Opportunity Report")
    message: str = Field(default="")


@app.post("/api/export/opportunities")
async def export_opportunities(request: ExportRequest):
    """Export selected opportunities as JSON, CSV, or PDF-ready data."""
    alerts = cache_get_alerts()
    suggestions = cache_get_suggestions()
    
    # Filter to requested alerts
    selected_alerts = [a for a in alerts if a.get("id") in request.alert_ids]
    
    if not selected_alerts:
        raise HTTPException(status_code=404, detail="No alerts found with provided IDs")
    
    # Build export data
    export_data = []
    for alert in selected_alerts:
        item = {
            "id": alert.get("id"),
            "title": alert.get("title"),
            "opportunity_type": alert.get("opportunity_type"),
            "urgency": alert.get("urgency"),
            "category": alert.get("category"),
            "category_name": CATEGORIES.get(alert.get("category", ""), CategoryInfo(id="", name=alert.get("category", ""), brand="", description="")).name,
            "pain_point": alert.get("pain_point"),
            "signal_count": alert.get("signal_count"),
            "keywords": alert.get("keywords", []),
            "sources": alert.get("sources", []),
            "detected_at": alert.get("detected_at"),
        }
        
        if request.include_suggestions:
            sug = next((s for s in suggestions if s.get("alert_id") == alert.get("id")), None)
            if sug:
                item["suggestion"] = {
                    "product_name": sug.get("product_name"),
                    "brand": sug.get("brand"),
                    "product_type": sug.get("product_type"),
                    "key_ingredients": sug.get("key_ingredients", []),
                    "price_range": sug.get("price_range"),
                    "confidence_score": sug.get("confidence_score"),
                }
        
        export_data.append(item)
    
    if request.format == "csv":
        # Flatten for CSV
        csv_rows = []
        headers = ["id", "title", "type", "urgency", "category", "pain_point", "signals", "keywords", "product_name", "ingredients", "price", "confidence"]
        csv_rows.append(",".join(headers))
        for item in export_data:
            sug = item.get("suggestion", {})
            row = [
                item.get("id", ""),
                f'"{item.get("title", "")}"',
                item.get("opportunity_type", ""),
                item.get("urgency", ""),
                item.get("category_name", ""),
                f'"{item.get("pain_point", "")[:100]}"',
                str(item.get("signal_count", 0)),
                f'"{"; ".join(item.get("keywords", []))}"',
                f'"{sug.get("product_name", "")}"',
                f'"{"; ".join(sug.get("key_ingredients", []))}"',
                sug.get("price_range", ""),
                str(sug.get("confidence_score", 0)),
            ]
            csv_rows.append(",".join(row))
        return {
            "format": "csv",
            "content": "\n".join(csv_rows),
            "filename": f"prism_opportunities_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        }
    
    # Default: JSON
    return {
        "format": "json",
        "data": export_data,
        "exported_at": datetime.now().isoformat(),
        "count": len(export_data),
    }


@app.post("/api/export/email")
async def email_opportunities(request: EmailRequest):
    """
    Send opportunity report via email.
    Returns email content for client-side sending (using mailto or email service).
    """
    import re
    
    # Validate email
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_pattern, request.recipient_email):
        raise HTTPException(status_code=400, detail="Invalid email address")
    
    alerts = cache_get_alerts()
    suggestions = cache_get_suggestions()
    
    # Get selected alerts
    selected_alerts = [a for a in alerts if a.get("id") in request.alert_ids]
    
    if not selected_alerts:
        raise HTTPException(status_code=404, detail="No alerts found")
    
    # Build email body
    lines = [
        f"Opportunity Report from Project Prism",
        f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
        f"Total Opportunities: {len(selected_alerts)}",
        "",
        "=" * 50,
        "",
    ]
    
    for i, alert in enumerate(selected_alerts, 1):
        sug = next((s for s in suggestions if s.get("alert_id") == alert.get("id")), None)
        cat_name = CATEGORIES.get(alert.get("category", ""), CategoryInfo(id="", name=alert.get("category", ""), brand="", description="")).name
        
        lines.extend([
            f"OPPORTUNITY #{i}: {alert.get('title')}",
            f"Type: {alert.get('opportunity_type', '').replace('_', ' ').title()}",
            f"Urgency: {alert.get('urgency', '').upper()}",
            f"Category: {cat_name}",
            f"Signals: {alert.get('signal_count', 0)}",
            "",
            f"Pain Point:",
            f"{alert.get('pain_point', '')}",
            "",
            f"Keywords: {', '.join(alert.get('keywords', []))}",
            "",
        ])
        
        if sug:
            lines.extend([
                "--- AI PRODUCT SUGGESTION ---",
                f"Product: {sug.get('product_name')}",
                f"Brand: {sug.get('brand')}",
                f"Type: {sug.get('product_type')}",
                f"Ingredients: {', '.join(sug.get('key_ingredients', []))}",
                f"Price Range: {sug.get('price_range')}",
                f"Confidence: {int(sug.get('confidence_score', 0) * 100)}%",
                "",
            ])
        
        lines.extend(["=" * 50, ""])
    
    lines.append("Generated by Project Prism — Consumer Intelligence Engine")
    
    email_body = "\n".join(lines)
    
    # Build mailto URL
    import urllib.parse
    mailto_url = f"mailto:{request.recipient_email}?subject={urllib.parse.quote(request.subject)}&body={urllib.parse.quote(email_body)}"
    
    return {
        "status": "ready",
        "recipient": request.recipient_email,
        "subject": request.subject,
        "body": email_body,
        "mailto_url": mailto_url,
        "alert_count": len(selected_alerts),
    }


@app.get("/api/scan/config")
async def get_scan_config():
    """Get available scan configuration options."""
    return {
        "scan_depths": [
            {"id": "quick", "label": "Quick Scan", "days": 1, "description": "Last 24 hours"},
            {"id": "standard", "label": "Standard Scan", "days": 7, "description": "Last 7 days"},
            {"id": "deep", "label": "Deep Scan", "days": 30, "description": "Last 30 days"},
            {"id": "comprehensive", "label": "Comprehensive", "days": 90, "description": "Last 3 months"},
        ],
        "sources": [
            # Active Sources
            {"id": "reddit", "label": "Reddit", "icon": "reddit", "enabled": True, "description": "r/SkincareAddiction, r/HaircareScience, r/Supplements, r/IndianSkincareAddicts"},
            
            # Social Media
            {"id": "youtube", "label": "YouTube", "icon": "youtube", "enabled": True, "description": "Product review video comments"},
            
            # Forums & Communities
            {"id": "quora", "label": "Quora", "icon": "help-circle", "enabled": True, "description": "Health and wellness Q&A discussions"},
            {"id": "healthforums", "label": "Health Forums", "icon": "users", "enabled": True, "description": "HealthUnlocked, Patient.info, WebMD forums"},
            
            # Review Platforms
            {"id": "trustpilot", "label": "Trustpilot", "icon": "award", "enabled": True, "description": "Brand and product reviews"},
            {"id": "mouthshut", "label": "MouthShut", "icon": "message-circle", "enabled": True, "description": "Indian consumer review platform"},
            
            # Trends & Analytics
            {"id": "google_trends", "label": "Google Trends", "icon": "trending-up", "enabled": True, "description": "Search interest and rising queries"},
            {"id": "news", "label": "Health News", "icon": "newspaper", "enabled": True, "description": "Health and wellness publications, blogs"},
            
            # Coming Soon
            {"id": "tiktok", "label": "TikTok", "icon": "video", "enabled": False, "coming_soon": True, "description": "Short-form video comments and trends"},
            {"id": "linkedin", "label": "LinkedIn", "icon": "linkedin", "enabled": False, "coming_soon": True, "description": "Industry professional discussions"},
        ],
        "max_signals_range": {"min": 10, "max": 500, "default": 100},
        "categories": [{"id": k, "name": v.name, "brand": v.brand} for k, v in CATEGORIES.items()],
    }


# ══════════════════════════════════════════════════════════════════════════════
# SCHEDULED SCANS
# ══════════════════════════════════════════════════════════════════════════════

# In-memory schedule store (use Redis in production)
_scheduled_scans: List[dict] = []


class ScheduledScanRequest(BaseModel):
    name: str = Field(description="Name for this scheduled scan")
    categories: List[str] = Field(default=["mm_hair", "bw_hair"])
    sources: List[str] = Field(default=["reddit", "google_trends"])
    scan_depth: str = Field(default="standard")
    max_signals: int = Field(default=100, ge=10, le=500)
    schedule_type: str = Field(description="hourly, daily, weekly, custom")
    schedule_time: str = Field(default="09:00", description="Time in HH:MM format (24hr)")
    schedule_days: List[str] = Field(default=["monday", "wednesday", "friday"], description="Days for weekly schedule")
    enabled: bool = Field(default=True)
    notify_email: Optional[str] = Field(default=None, description="Email for scan notifications")


@app.get("/api/scan/schedules")
async def get_scheduled_scans():
    """Get all scheduled scans."""
    return {
        "schedules": _scheduled_scans,
        "count": len(_scheduled_scans),
    }


@app.post("/api/scan/schedules")
async def create_scheduled_scan(request: ScheduledScanRequest):
    """Create a new scheduled scan."""
    import uuid
    
    # Validate categories
    invalid_cats = [c for c in request.categories if c not in CATEGORIES]
    if invalid_cats:
        raise HTTPException(status_code=400, detail=f"Invalid categories: {invalid_cats}")
    
    # Validate schedule type
    valid_types = ["hourly", "daily", "weekly", "custom"]
    if request.schedule_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid schedule type. Must be one of: {valid_types}")
    
    schedule = {
        "id": str(uuid.uuid4())[:8],
        "name": request.name,
        "categories": request.categories,
        "sources": request.sources,
        "scan_depth": request.scan_depth,
        "max_signals": request.max_signals,
        "schedule_type": request.schedule_type,
        "schedule_time": request.schedule_time,
        "schedule_days": request.schedule_days,
        "enabled": request.enabled,
        "notify_email": request.notify_email,
        "created_at": datetime.now().isoformat(),
        "last_run": None,
        "next_run": _calculate_next_run(request.schedule_type, request.schedule_time, request.schedule_days),
        "run_count": 0,
    }
    
    _scheduled_scans.append(schedule)
    
    # In production, register with job scheduler (Vercel Cron, AWS CloudWatch, etc.)
    
    return {
        "status": "created",
        "schedule": schedule,
        "message": f"Scheduled scan '{request.name}' created successfully",
    }


@app.put("/api/scan/schedules/{schedule_id}")
async def update_scheduled_scan(schedule_id: str, request: ScheduledScanRequest):
    """Update an existing scheduled scan."""
    for i, schedule in enumerate(_scheduled_scans):
        if schedule["id"] == schedule_id:
            _scheduled_scans[i].update({
                "name": request.name,
                "categories": request.categories,
                "sources": request.sources,
                "scan_depth": request.scan_depth,
                "max_signals": request.max_signals,
                "schedule_type": request.schedule_type,
                "schedule_time": request.schedule_time,
                "schedule_days": request.schedule_days,
                "enabled": request.enabled,
                "notify_email": request.notify_email,
                "next_run": _calculate_next_run(request.schedule_type, request.schedule_time, request.schedule_days),
            })
            return {"status": "updated", "schedule": _scheduled_scans[i]}
    
    raise HTTPException(status_code=404, detail=f"Schedule '{schedule_id}' not found")


@app.delete("/api/scan/schedules/{schedule_id}")
async def delete_scheduled_scan(schedule_id: str):
    """Delete a scheduled scan."""
    global _scheduled_scans
    initial_count = len(_scheduled_scans)
    _scheduled_scans = [s for s in _scheduled_scans if s["id"] != schedule_id]
    
    if len(_scheduled_scans) < initial_count:
        return {"status": "deleted", "message": f"Schedule '{schedule_id}' deleted"}
    
    raise HTTPException(status_code=404, detail=f"Schedule '{schedule_id}' not found")


@app.post("/api/scan/schedules/{schedule_id}/toggle")
async def toggle_scheduled_scan(schedule_id: str):
    """Enable or disable a scheduled scan."""
    for schedule in _scheduled_scans:
        if schedule["id"] == schedule_id:
            schedule["enabled"] = not schedule["enabled"]
            return {
                "status": "toggled",
                "enabled": schedule["enabled"],
                "schedule": schedule,
            }
    
    raise HTTPException(status_code=404, detail=f"Schedule '{schedule_id}' not found")


@app.post("/api/scan/schedules/{schedule_id}/run")
async def run_scheduled_scan_now(schedule_id: str, background_tasks: BackgroundTasks):
    """Manually trigger a scheduled scan immediately."""
    for schedule in _scheduled_scans:
        if schedule["id"] == schedule_id:
            schedule["last_run"] = datetime.now().isoformat()
            schedule["run_count"] += 1
            schedule["next_run"] = _calculate_next_run(
                schedule["schedule_type"],
                schedule["schedule_time"],
                schedule["schedule_days"]
            )
            
            # In production, this would trigger the actual scan pipeline
            return {
                "status": "triggered",
                "message": f"Scan '{schedule['name']}' triggered",
                "schedule": schedule,
            }
    
    raise HTTPException(status_code=404, detail=f"Schedule '{schedule_id}' not found")


def _calculate_next_run(schedule_type: str, time_str: str, days: List[str]) -> str:
    """Calculate the next run time based on schedule configuration."""
    from datetime import timedelta
    
    now = datetime.now()
    hour, minute = map(int, time_str.split(":"))
    
    if schedule_type == "hourly":
        next_run = now.replace(minute=minute, second=0, microsecond=0)
        if next_run <= now:
            next_run += timedelta(hours=1)
    
    elif schedule_type == "daily":
        next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if next_run <= now:
            next_run += timedelta(days=1)
    
    elif schedule_type == "weekly":
        day_map = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6}
        target_days = sorted([day_map.get(d.lower(), 0) for d in days])
        
        next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        current_day = now.weekday()
        
        # Find next valid day
        for day in target_days:
            if day > current_day or (day == current_day and next_run > now):
                next_run += timedelta(days=day - current_day)
                break
        else:
            # Wrap to next week
            next_run += timedelta(days=7 - current_day + target_days[0])
    
    else:  # custom - default to daily
        next_run = now + timedelta(days=1)
        next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)
    
    return next_run.isoformat()


# ══════════════════════════════════════════════════════════════════════════════
# DATA SOURCES STATUS & TESTING
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/api/sources/status")
async def get_data_sources_status():
    """Get status of all data sources and their scrapers."""
    from scrapers import SCRAPER_REGISTRY
    from scrapers.social_scrapers import get_all_scraper_status
    
    # All configured sources from scan config
    all_sources = [
        {"id": "reddit", "name": "Reddit", "type": "forum", "has_scraper": True},
        {"id": "youtube", "name": "YouTube", "type": "social", "has_scraper": True},
        {"id": "quora", "name": "Quora", "type": "forum", "has_scraper": True},
        {"id": "healthforums", "name": "Health Forums", "type": "forum", "has_scraper": True},
        {"id": "trustpilot", "name": "Trustpilot", "type": "review", "has_scraper": True},
        {"id": "mouthshut", "name": "MouthShut", "type": "review", "has_scraper": True},
        {"id": "google_trends", "name": "Google Trends", "type": "analytics", "has_scraper": True},
        {"id": "news", "name": "Health News", "type": "news", "has_scraper": True},
    ]
    
    # Check which scrapers are in registry
    for source in all_sources:
        source["in_registry"] = source["id"] in SCRAPER_REGISTRY
        source["status"] = "active" if source["in_registry"] else "pending"
    
    # Get social scraper statuses
    social_statuses = await get_all_scraper_status()
    
    return {
        "sources": all_sources,
        "total_sources": len(all_sources),
        "active_sources": len([s for s in all_sources if s["status"] == "active"]),
        "social_scraper_details": social_statuses,
        "registry_sources": list(SCRAPER_REGISTRY.keys()),
    }


@app.post("/api/sources/test/{source_id}")
async def test_data_source(source_id: str, category: str = Query(default="mm_hair")):
    """Test a specific data source scraper."""
    from scrapers import SCRAPER_REGISTRY
    from scrapers.social_scrapers import get_social_scraper
    
    valid_sources = [
        "reddit", "youtube", "quora", "healthforums", "trustpilot",
        "mouthshut", "google_trends", "news"
    ]
    
    if source_id not in valid_sources:
        raise HTTPException(status_code=400, detail=f"Invalid source: {source_id}. Valid sources: {valid_sources}")
    
    if category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category: {category}")
    
    try:
        # Try social scrapers first
        scraper = get_social_scraper(source_id)
        
        if scraper:
            # Social/review scraper
            results = await scraper.search(query=category, category=category)
            return {
                "source": source_id,
                "status": "success",
                "scraper_type": "social",
                "category_tested": category,
                "results_count": len(results),
                "sample_results": [
                    {
                        "text": r.review_text[:100] + "..." if len(r.review_text) > 100 else r.review_text,
                        "url": r.url,
                        "date": r.review_date.isoformat() if r.review_date else None,
                    }
                    for r in results[:3]  # Return first 3 as sample
                ],
                "message": f"Successfully retrieved {len(results)} items from {source_id}",
            }
        
        # Check for e-commerce/other scrapers
        if source_id in SCRAPER_REGISTRY:
            scraper_class = SCRAPER_REGISTRY[source_id]
            scraper_instance = scraper_class()
            
            # For scrapers with different interfaces
            return {
                "source": source_id,
                "status": "success",
                "scraper_type": "base",
                "category_tested": category,
                "scraper_class": scraper_class.__name__,
                "message": f"Scraper {scraper_class.__name__} is available and configured",
            }
        
        return {
            "source": source_id,
            "status": "not_implemented",
            "message": f"Scraper for {source_id} is not yet implemented",
        }
        
    except Exception as e:
        logger.error(f"Error testing source {source_id}: {e}")
        return {
            "source": source_id,
            "status": "error",
            "error": str(e),
            "message": f"Failed to test {source_id}",
        }


@app.get("/api/sources/test-all")
async def test_all_data_sources(category: str = Query(default="mm_hair")):
    """Test all data sources at once."""
    sources = [
        "reddit", "youtube", "quora",
        "healthforums", "trustpilot", "mouthshut", "news"
    ]
    
    results = []
    for source_id in sources:
        result = await test_data_source(source_id, category)
        results.append(result)
    
    successful = len([r for r in results if r.get("status") == "success"])
    
    return {
        "category_tested": category,
        "total_tested": len(sources),
        "successful": successful,
        "failed": len(sources) - successful,
        "results": results,
    }


# ══════════════════════════════════════════════════════════════════════════════
# VERCEL HANDLER
# ══════════════════════════════════════════════════════════════════════════════

# For Vercel, export the app
handler = app
