# InsightForge (Project Prism)

**Consumer-to-Product Intelligence Engine for Indian Wellness & Personal Care Brands**

InsightForge converts consumer conversations, reviews, and search behavior into validated product blueprints — complete with sourcing, unit economics, and marketing strategy.

## Features

- **Opportunity Radar** — Real-time detection of market gaps, pain points, and emerging trends
- **Multi-Source Scraping** — Reddit, YouTube, social media, Google Trends
- **AI-Powered Analysis** — Groq LLM for concept generation and insights
- **Product Brief Generation** — Complete blueprints with economics and GTM strategy
- **Dark Mode** — Full dark/light theme support
- **Scan History** — Track and compare previous scans

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- Groq API key ([get one here](https://console.groq.com/))

### Installation

```bash
# Clone and enter directory
cd insightforge

# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd web
npm install
cd ..

# Set up environment variables
copy .env.template .env
# Edit .env with your API keys
```

### Running Locally

```bash
# Terminal 1: Start API server
cd insightforge
uvicorn api.index:app --reload --port 8000

# Terminal 2: Start frontend
cd insightforge/web
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) to access the dashboard.

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GROQ_API_KEY` | Yes | Groq API key for LLM |
| `UPSTASH_REDIS_REST_URL` | Production | Upstash Redis URL for caching |
| `UPSTASH_REDIS_REST_TOKEN` | Production | Upstash Redis token |
| `YOUTUBE_API_KEY` | Optional | YouTube Data API v3 key |
| `SENTRY_DSN` | Optional | Sentry error tracking DSN |
| `ENVIRONMENT` | Optional | `development` or `production` |

See [.env.template](.env.template) for all configuration options.

## CLI Commands

```bash
# Run full pipeline for a category
python main.py pipeline --category mm_hair

# Run scraping only
python main.py scrape --category bw_face

# Show configuration
python main.py info
```

### CLI Options
| Option | Short | Description |
|--------|-------|-------------|
| `--category` | `-c` | Product category (see below) |
| `--max-pages` | `-p` | Max pages per scraper (default: 3) |
| `--max-concepts` | `-n` | Max concepts to generate (default: 10) |

## Supported Categories

### Mosaic Wellness Brands
| Brand | Categories |
|-------|------------|
| **Man Matters** | `mm_hair`, `mm_beard`, `mm_nutrition`, `mm_performance`, `mm_skin`, `mm_hygiene` |
| **Be Bodywise** | `bw_hair`, `bw_body`, `bw_face`, `bw_sun`, `bw_health` |
| **Little Joys** | `lj_kids` |
| **Root Labs** | `rl_ayurveda`, `rl_energy` |

### General Categories
`mens_haircare`, `womens_haircare`, `mens_skincare`, `womens_skincare`, `mens_supplements`, `womens_supplements`, `acne`, `skincare`, `supplements`, `wellness`, `weight_management`, `sleep_stress`, `sexual_wellness`

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Web Dashboard                            │
│           (Firebase Hosting: Next.js + Tailwind CSS)            │
├─────────────────────────────────────────────────────────────────┤
│                         FastAPI Backend                         │
│                  (api/index.py on Cloud Run)                    │
├─────────────────────────────────────────────────────────────────┤
│  Scrapers  │  NLP/Analysis  │  Generation  │  Economics/GTM    │
│  - Reddit  │  - Sentiment   │  - RAG       │  - Unit Economics │
│  - YouTube │  - Clustering  │  - Groq LLM  │  - COGS Model     │
│  - Trends  │  - Topics      │  - ChromaDB  │  - Marketing      │
└─────────────────────────────────────────────────────────────────┘
```

### Module Structure
| Module | Purpose |
|--------|---------|
| `api/` | FastAPI backend, caching, rate limiting, monitoring |
| `scrapers/` | Reddit, YouTube, social media, Google Trends scrapers |
| `nlp/` | Sentiment analysis, clustering, topic modeling, trend detection |
| `analysis/` | Gap detection, competition analysis, opportunity scoring |
| `generation/` | RAG pipeline (ChromaDB), Groq LLM concept generation |
| `economics/` | Unit economics, COGS model, sensitivity analysis |
| `sourcing/` | Supplier aggregation, availability scoring |
| `marketing/` | Multi-agent GTM strategy generation |
| `radar/` | Opportunity radar, signal detection, brand matching |
| `web/` | Next.js frontend with React components |

## Tech Stack

### Backend
- **Runtime**: Python 3.10+
- **Framework**: FastAPI
- **LLM**: Groq (LLaMA 3.3 70B)
- **Vector DB**: ChromaDB
- **Cache**: Upstash Redis
- **NLP**: BERTopic, sentence-transformers

### Frontend
- **Framework**: Next.js 16 with React 19
- **Styling**: Tailwind CSS
- **Icons**: Lucide React
- **State**: React Context (Theme)

### Infrastructure
- **Frontend Deployment**: Firebase Hosting (Static Export)
- **Backend Deployment**: GCP Cloud Run (Dockerized)
- **Monitoring**: Sentry
- **CI/CD**: Google Cloud Build

## Deployment

The project is deployed fully severless on Google Cloud Platform and Firebase.

### Live URLs
- **Frontend / Dashboard**: [https://project-prism-mosaic.web.app](https://project-prism-mosaic.web.app)
- **Backend API**: `https://project-prism-api-525458853940.us-central1.run.app`

### Deployment Commands

**Deploy Frontend (Firebase):**
```bash
cd insightforge/web
npm run build
cd ..
firebase deploy --only hosting --project project-prism-mosaic
```

**Deploy Backend (Cloud Run):**
```bash
# Build image
gcloud builds submit . --tag="us-central1-docker.pkg.dev/project-prism-mosaic/project-prism/api:latest" --project=project-prism-mosaic --region=us-central1

# Deploy to Cloud Run
gcloud run deploy project-prism-api --image="us-central1-docker.pkg.dev/project-prism-mosaic/project-prism/api:latest" --region=us-central1 --platform=managed --allow-unauthenticated --project=project-prism-mosaic
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/categories` | GET | List available categories |
| `/api/scan` | POST | Start opportunity scan |
| `/api/alerts` | GET | Get opportunity alerts |
| `/api/suggestions` | GET | Get product suggestions |
| `/api/scan-history` | GET | Get scan history |

## Output

Each product brief includes:
- Product name, target persona, core pain point
- Formulation direction & suggested format
# InsightForge

InsightForge (Project Prism) turns consumer feedback and market signals into product opportunities for wellness and personal-care teams. It combines source collection, NLP analysis, opportunity scoring, and AI-assisted product planning in a web dashboard and Python pipeline.

## What It Does

- Collects signals from sources such as Reddit, social platforms, YouTube, suppliers, and Google Trends.
- Cleans and analyzes feedback with sentiment, topic, and complaint-clustering workflows.
- Identifies market gaps and ranks product opportunities.
- Generates product concepts, unit economics, sourcing suggestions, and go-to-market plans.
- Presents alerts, suggestions, and scan history through a Next.js dashboard backed by a FastAPI API.

Generated recommendations are research aids. Validate consumer evidence, supplier information, costs, and regulatory requirements before making business decisions.

## Technology

- **API and pipeline:** Python, FastAPI, Pydantic
- **Analysis:** NLP, clustering, trend and market-gap analysis
- **Generation:** Groq LLM integration and ChromaDB-backed retrieval
- **Web app:** Next.js, React, and Tailwind CSS
- **Operations:** Redis-compatible caching, Sentry monitoring, Firebase Hosting, and Google Cloud Run

## Run Locally

### Requirements

- Python 3.10 or later
- Node.js 20.9 or later
- npm
- A Groq API key for AI-generated concepts and plans

### Install

```powershell
git clone https://github.com/VishnuChai05/insightforge.git
Set-Location insightforge

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

Copy-Item .env.template .env
```

On macOS or Linux, activate the virtual environment with `source .venv/bin/activate` and copy the template with `cp .env.template .env`.

Add your own credentials to `.env`. Never commit this file. The template contains placeholders; see [`.env.template`](.env.template) for the available settings.

Install and start the web app in a second terminal:

```powershell
Set-Location insightforge/web
npm install
npm run dev
```

Start the API in the first terminal from the repository root:

```powershell
python -m uvicorn api.index:app --reload --port 8000
```

The dashboard is available at [http://localhost:3000](http://localhost:3000). FastAPI's interactive API documentation is at [http://localhost:8000/docs](http://localhost:8000/docs).

## Python CLI

Run these commands from the repository root. Use `python main.py --help` for the current command list.

```bash
# Run the full research and product-brief pipeline
python main.py pipeline --category mm_hair --max-pages 3 --max-concepts 5

# Collect source data only
python main.py scrape --category bw_face --max-pages 2

# Analyze a category
python main.py analyze --category mm_hair

# Display configuration information
python main.py info
```

Results from the pipeline are written under `output/`. Common configured categories include `mm_hair`, `mm_beard`, `bw_hair`, `bw_face`, `lj_kids`, and `rl_ayurveda`; see `.env.template` and `config/settings.py` for the full list.

## Configuration

| Variable | Purpose |
| --- | --- |
| `GROQ_API_KEY` | Enables Groq-powered concept and plan generation. |
| `SCRAPERAPI_KEY` | Optional proxy integration for scraper requests. |
| `UPSTASH_REDIS_REST_URL` | Optional Redis-compatible cache endpoint. |
| `UPSTASH_REDIS_REST_TOKEN` | Optional cache credential. |
| `SENTRY_DSN` | Optional error monitoring. |
| `YOUTUBE_API_KEY` | Optional YouTube Data API access. |
| `ENVIRONMENT`, `LOG_LEVEL`, `APP_VERSION` | Runtime and logging settings. |

Keep real keys in your local `.env` or a deployment secrets manager. Do not put credentials in source files, screenshots, issues, or commits. If a key has been exposed, revoke and replace it with its provider.

## Project Layout

| Path | Responsibility |
| --- | --- |
| `api/` | FastAPI routes, caching, sanitization, rate limits, and monitoring |
| `scrapers/` | Source-specific collection and orchestration |
| `pipeline/`, `nlp/`, `analysis/` | Cleaning, text analysis, and opportunity scoring |
| `radar/` | Signal detection, matching, and opportunity suggestions |
| `generation/` | Retrieval and AI-assisted concept generation |
| `economics/`, `sourcing/`, `marketing/` | Product economics, supplier intelligence, and launch planning |
| `web/` | Next.js dashboard |
| `tests/` | Python API, integration, and workflow tests |

## Tests

Run the backend tests from the repository root:

```bash
pytest
```

Run frontend tests from `web/`:

```bash
npm test
```

## Deployment

Deployment configuration and project-specific steps are documented in [`DEPLOYMENT.md`](DEPLOYMENT.md). The repository includes Cloud Run and Firebase deployment scripts; deployment requires the appropriate Google Cloud and Firebase permissions and configured secrets.

## License and Visibility

The project is marked **Proprietary - Mosaic Wellness Internal Use Only**. Making the repository public only makes its source visible; it does not grant permission to use, modify, or redistribute the code. Contact the repository owner with licensing questions.
