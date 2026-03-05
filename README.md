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
│               (Next.js + React + Tailwind CSS)                  │
├─────────────────────────────────────────────────────────────────┤
│                         FastAPI Backend                         │
│                    (api/index.py on Vercel)                     │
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
- **Deployment**: Vercel (Serverless)
- **Monitoring**: Sentry
- **CI/CD**: Vercel Git Integration

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed Vercel deployment instructions.

Quick deploy:
```bash
# Install Vercel CLI
npm install -g vercel

# Deploy
vercel --prod
```

Set environment variables in Vercel dashboard before deploying.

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
- Price band & competitive positioning
- Unit economics (COGS, margin, break-even)
- Raw material sourcing plan
- GTM marketing blueprint
- Cited consumer evidence

Output saved to `./output/` as Markdown and JSON.

## Development

```bash
# Run tests
pytest

# Run specific test file
pytest tests/test_api.py -v

# Check for errors
python -m py_compile main.py
```

## License

Proprietary - Mosaic Wellness Internal Use Only
