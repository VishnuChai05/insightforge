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

# Railway sets PORT env variable
ENV PORT=8000
EXPOSE $PORT

# Start command - use shell form to expand $PORT
CMD uvicorn api.index:app --host 0.0.0.0 --port $PORT
