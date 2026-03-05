# InsightForge Production Deployment Checklist

## Pre-Deployment

### Environment Variables (Vercel Dashboard)
- [ ] `GROQ_API_KEY` - Your Groq API key
- [ ] `UPSTASH_REDIS_REST_URL` - Upstash Redis URL (for caching/rate limiting)
- [ ] `UPSTASH_REDIS_REST_TOKEN` - Upstash Redis token
- [ ] `SENTRY_DSN` - (Optional) Sentry error tracking DSN
- [ ] `ENVIRONMENT` - Set to `production`
- [ ] `LOG_LEVEL` - Set to `INFO` or `WARNING`
- [ ] `APP_VERSION` - Your app version (e.g., `1.0.0`)

### Upstash Redis Setup
1. Create account at [Upstash](https://upstash.com/)
2. Create a new Redis database
3. Copy REST URL and REST Token to Vercel environment variables

### Sentry Setup (Optional)
1. Create account at [Sentry](https://sentry.io/)
2. Create a new Python project
3. Copy DSN to `SENTRY_DSN` environment variable

## Deployment Steps

### 1. Install Vercel CLI
```bash
npm install -g vercel
```

### 2. Link Project
```bash
cd insightforge
vercel link
```

### 3. Set Environment Variables
```bash
vercel env add GROQ_API_KEY production
vercel env add UPSTASH_REDIS_REST_URL production
vercel env add UPSTASH_REDIS_REST_TOKEN production
# Optional
vercel env add SENTRY_DSN production
```

### 4. Deploy
```bash
# Preview deployment
vercel

# Production deployment
vercel --prod
```

## Post-Deployment Verification

### API Health Check
```bash
curl https://your-domain.vercel.app/api/health
```
Expected response:
```json
{"status": "healthy", "version": "1.0.0", "timestamp": "..."}
```

### Frontend Check
- [ ] Homepage loads correctly
- [ ] Dark mode toggles properly
- [ ] Opportunity Radar page loads
- [ ] Scan configuration works
- [ ] Legend panel displays correctly

### API Endpoints to Test
- [ ] `GET /api/health` - Health check
- [ ] `GET /api/categories` - List categories
- [ ] `POST /api/scan` - Start a scan
- [ ] `GET /api/alerts` - Get alerts
- [ ] `GET /api/suggestions` - Get suggestions

## Monitoring

### Sentry Dashboard
- Monitor for errors in production
- Set up alerts for critical issues

### Vercel Analytics
- Enable in Vercel dashboard
- Monitor response times and errors

## Rollback

If issues occur:
```bash
# List deployments
vercel ls

# Rollback to previous
vercel rollback [deployment-url]
```

## Security Checklist

- [x] No hardcoded secrets in code
- [x] Environment variables for all sensitive data
- [x] Rate limiting enabled via Upstash Redis
- [x] Input sanitization on all API endpoints
- [x] CORS configured for production domains
- [x] Error monitoring with Sentry

## Files Cleaned Up

The following development-only files have been removed:
- `check_groq_api.py` - Debug script
- `test_scrapers.py` (root) - Duplicate test file

Unused imports have been cleaned from:
- `main.py`
- `api/index.py`
