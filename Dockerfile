FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (better layer caching)
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

# Copy application code
COPY api/ ./api/
COPY analysis/ ./analysis/
COPY config/ ./config/
COPY economics/ ./economics/
COPY generation/ ./generation/
COPY marketing/ ./marketing/
COPY nlp/ ./nlp/
COPY pipeline/ ./pipeline/
COPY radar/ ./radar/
COPY scrapers/ ./scrapers/
COPY sourcing/ ./sourcing/
COPY models.py .
COPY start.sh .

# Make startup script executable
RUN chmod +x /app/start.sh

# Cloud Run sets PORT env variable (default 8080)
ENV PORT=8080
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:${PORT}/api/health || exit 1

CMD ["/app/start.sh"]
