# Deploying Project Prism to Vercel

This guide walks you through deploying Project Prism to Vercel with a Next.js frontend and Python FastAPI backend.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                        Vercel                           │
├─────────────────────────────────────────────────────────┤
│  ┌─────────────────┐     ┌─────────────────────────┐   │
│  │   Next.js       │     │   Python Serverless     │   │
│  │   Frontend      │────▶│   FastAPI Backend       │   │
│  │   (Static)      │     │   /api/*                │   │
│  └─────────────────┘     └─────────────────────────┘   │
│          │                         │                    │
│          ▼                         ▼                    │
│  ┌─────────────────┐     ┌─────────────────────────┐   │
│  │   CDN Cache     │     │   Groq LLM API          │   │
│  └─────────────────┘     │   (External)            │   │
│                          └─────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

## Prerequisites

1. [Vercel Account](https://vercel.com/signup)
2. [Node.js 18+](https://nodejs.org/)
3. [Groq API Key](https://console.groq.com/)
4. Git repository (GitHub/GitLab/Bitbucket)

## Quick Deploy

### Option 1: Deploy from GitHub

1. Push your code to GitHub:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/Project Prism.git
   git push -u origin main
   ```

2. Go to [vercel.com/new](https://vercel.com/new)

3. Import your repository

4. Configure environment variables:
   - `GROQ_API_KEY`: Your Groq API key

5. Click **Deploy**

### Option 2: Deploy with Vercel CLI

1. Install Vercel CLI:
   ```bash
   npm i -g vercel
   ```

2. Login:
   ```bash
   vercel login
   ```

3. Deploy:
   ```bash
   cd Project Prism
   vercel
   ```

4. Set environment variables:
   ```bash
   vercel env add GROQ_API_KEY
   ```

## Project Structure for Vercel

```
Project Prism/
├── api/
│   └── index.py          # FastAPI serverless function
├── web/
│   ├── pages/            # Next.js pages
│   ├── components/       # React components
│   ├── styles/           # CSS/Tailwind
│   └── package.json      # Frontend dependencies
├── vercel.json           # Vercel configuration
├── requirements-api.txt  # Python dependencies (minimal)
└── requirements.txt      # Full Python dependencies (local dev)
```

## Configuration

### vercel.json

```json
{
  "version": 2,
  "buildCommand": "cd web && npm run build",
  "outputDirectory": "web/out",
  "installCommand": "pip install -r requirements-api.txt && cd web && npm install",
  "rewrites": [
    { "source": "/api/:path*", "destination": "/api/index.py" }
  ],
  "functions": {
    "api/index.py": {
      "runtime": "python3.11",
      "maxDuration": 60
    }
  }
}
```

### Environment Variables

Set these in Vercel Dashboard → Settings → Environment Variables:

| Variable | Description | Required |
|----------|-------------|----------|
| `GROQ_API_KEY` | Groq API key for LLM | Yes |
| `LOG_LEVEL` | Logging level (INFO/DEBUG) | No |

## Local Development

### Backend (FastAPI)

```bash
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements-api.txt

# Run FastAPI
uvicorn api.index:app --reload --port 8000
```

### Frontend (Next.js)

```bash
cd web
npm install
npm run dev
```

Visit: http://localhost:3000

## Limitations & Solutions

### Serverless Execution Limits

Vercel has execution time limits:
- **Hobby**: 10 seconds
- **Pro**: 60 seconds

**Solutions:**

1. **Caching**: API responses are cached in-memory
2. **Demo Data**: Use `/api/demo/seed` to populate sample data
3. **External Queue**: For production, use Upstash Redis for job queues

### Heavy ML Dependencies

The full `requirements.txt` includes heavy packages (torch, transformers). 
For Vercel, we use `requirements-api.txt` with minimal dependencies.

**For full ML features:**
- Run the full pipeline locally
- Store results in a database
- Serve cached results via Vercel

### Scraping Limitations

Web scraping in serverless functions may trigger rate limits or timeouts.

**Solutions:**
1. Pre-scrape data locally and cache
2. Use external scraping services (ScrapingBee, Browserless)
3. Schedule scraping via Vercel Cron (Pro feature)

## Production Checklist

- [ ] Set `LOG_LEVEL=INFO` in production
- [ ] Configure CORS for your domain in `api/index.py`
- [ ] Add error tracking (Sentry)
- [ ] Set up database for persistence (Vercel Postgres/Supabase)
- [ ] Enable Vercel Analytics
- [ ] Configure custom domain

## Troubleshooting

### Build Fails

```
Error: Python dependency installation failed
```

Solution: Ensure `requirements-api.txt` has compatible packages

### API Returns 500

Check Vercel logs:
```bash
vercel logs
```

Common issues:
- Missing environment variables
- Import errors (check Python path)
- Timeout exceeded

### Frontend Not Loading

```bash
cd web
npm run build  # Check for build errors
```

## Upgrading

To add full ML capabilities:

1. Use Vercel KV or external Redis for caching
2. Deploy heavy compute to a separate service (Railway, Render)
3. Call external service from Vercel API routes

## Cost Considerations

| Plan | Price | Limits |
|------|-------|--------|
| Hobby | Free | 100GB bandwidth, 10s functions |
| Pro | $20/mo | 1TB bandwidth, 60s functions |
| Enterprise | Custom | Unlimited |

For full Project Prism pipeline with scraping and ML, consider:
- **Pro plan** for longer function execution
- **External compute** for heavy ML workloads
- **Vercel Postgres** for data persistence

## Support

- [Vercel Documentation](https://vercel.com/docs)
- [FastAPI on Vercel](https://vercel.com/docs/functions/runtimes/python)
- [Next.js Documentation](https://nextjs.org/docs)
