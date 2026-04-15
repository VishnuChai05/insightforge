#!/usr/bin/env bash
# =============================================================
# Project Prism — GCP Cloud Run Deployment Script
# Run from the insightforge/ directory
# =============================================================
set -euo pipefail

PROJECT_ID="project-prism-mosaic"
REGION="us-central1"
SERVICE_NAME="project-prism-api"
REPO_NAME="project-prism"
IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/$REPO_NAME/api"

echo "================================================"
echo " Project Prism — Cloud Run Deployment"
echo " Project: $PROJECT_ID"
echo " Region:  $REGION"
echo "================================================"
echo ""

# Step 1: Set project
echo "[1/7] Setting active GCP project..."
gcloud config set project "$PROJECT_ID"

# Step 2: Enable required APIs
echo "[2/7] Enabling required APIs..."
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  cloudbuild.googleapis.com \
  --quiet

# Step 3: Create Artifact Registry repo (idempotent)
echo "[3/7] Creating Artifact Registry repository..."
gcloud artifacts repositories create "$REPO_NAME" \
  --repository-format=docker \
  --location="$REGION" \
  --description="Project Prism Docker images" \
  --quiet 2>/dev/null || echo "  (Repository already exists, skipping)"

# Step 4: Configure Docker auth
echo "[4/7] Configuring Docker authentication..."
gcloud auth configure-docker "$REGION-docker.pkg.dev" --quiet

# Step 5: Build and push Docker image
echo "[5/7] Building and pushing Docker image..."
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
docker build -t "$IMAGE:$TIMESTAMP" -t "$IMAGE:latest" .
docker push "$IMAGE:$TIMESTAMP"
docker push "$IMAGE:latest"

# Step 6: Create secrets in Secret Manager (skip if already exist)
echo "[6/7] Setting up secrets..."
create_secret() {
  local name=$1
  local value=$2
  if ! gcloud secrets describe "$name" --project="$PROJECT_ID" &>/dev/null; then
    echo "  Creating secret: $name"
    echo -n "$value" | gcloud secrets create "$name" --data-file=- --project="$PROJECT_ID"
  else
    echo "  Updating secret: $name"
    echo -n "$value" | gcloud secrets versions add "$name" --data-file=- --project="$PROJECT_ID"
  fi
}

# Load from .env file
if [ -f ".env" ]; then
  export $(grep -v '^#' .env | grep -v '^$' | xargs)
  create_secret "GROQ_API_KEY" "${GROQ_API_KEY:-}"
  create_secret "UPSTASH_REDIS_REST_URL" "${UPSTASH_REDIS_REST_URL:-}"
  create_secret "UPSTASH_REDIS_REST_TOKEN" "${UPSTASH_REDIS_REST_TOKEN:-}"
  create_secret "SENTRY_DSN" "${SENTRY_DSN:-}"
else
  echo "  WARNING: .env file not found — secrets not created. Set them manually."
fi

# Step 7: Deploy to Cloud Run
echo "[7/7] Deploying to Cloud Run..."
gcloud run deploy "$SERVICE_NAME" \
  --image="$IMAGE:$TIMESTAMP" \
  --region="$REGION" \
  --platform=managed \
  --allow-unauthenticated \
  --memory=512Mi \
  --cpu=1 \
  --max-instances=5 \
  --min-instances=0 \
  --timeout=120s \
  --set-env-vars="ENVIRONMENT=production,LOG_LEVEL=INFO,APP_VERSION=1.0.0" \
  --update-secrets="GROQ_API_KEY=GROQ_API_KEY:latest,UPSTASH_REDIS_REST_URL=UPSTASH_REDIS_REST_URL:latest,UPSTASH_REDIS_REST_TOKEN=UPSTASH_REDIS_REST_TOKEN:latest,SENTRY_DSN=SENTRY_DSN:latest" \
  --quiet

SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
  --region="$REGION" \
  --format="value(status.url)")

echo ""
echo "================================================"
echo " ✅ Cloud Run deployment complete!"
echo " Service URL: $SERVICE_URL"
echo " Health check: $SERVICE_URL/api/health"
echo "================================================"
echo ""
echo "Next: Run ./deploy_firebase.sh to deploy the frontend"
echo "      and update firebase.json with the service ID."
