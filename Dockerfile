FROM python:3.11-slim

WORKDIR /app

# Install dependencies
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
COPY output/ ./output/
COPY pipeline/ ./pipeline/
COPY radar/ ./radar/
COPY scrapers/ ./scrapers/
COPY sourcing/ ./sourcing/
COPY models.py .
COPY start.sh .

# Make startup script executable
RUN chmod +x /app/start.sh

# Railway sets PORT env variable
ENV PORT=8000
EXPOSE 8000

CMD ["/app/start.sh"]
