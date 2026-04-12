#!/usr/bin/env bash
# ============================================================================
# DocuMind QA — Quick Deploy to GCP Cloud Run
# ============================================================================
#
# This is the FAST path (no Terraform). For IaC, use main.tf instead.
#
# Prerequisites:
#   1. gcloud CLI:     brew install google-cloud-sdk
#   2. Login:          gcloud auth login
#   3. Set project:    gcloud config set project <your-project-id>
#   4. Enable APIs:    gcloud services enable run.googleapis.com \
#                        artifactregistry.googleapis.com \
#                        cloudbuild.googleapis.com \
#                        secretmanager.googleapis.com
#   5. Env vars:       OPENAI_API_KEY, MILVUS_URI, MILVUS_TOKEN must be set
#
# Usage:
#   chmod +x infra/gcp/deploy.sh
#   export GCP_PROJECT_ID=my-project-123
#   ./infra/gcp/deploy.sh
#
# Teardown:
#   ./infra/gcp/teardown.sh
# ============================================================================
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?ERROR: Set GCP_PROJECT_ID environment variable}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="${GCP_SERVICE_NAME:-documind-qa}"
REPO_NAME="${SERVICE_NAME}"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/documind"

echo "============================================"
echo "  DocuMind QA -> GCP Cloud Run"
echo "============================================"
echo "  Project:   $PROJECT_ID"
echo "  Region:    $REGION"
echo "  Service:   $SERVICE_NAME"
echo "============================================"
echo ""

# ------- Pre-flight checks -------
command -v gcloud >/dev/null 2>&1 || { echo "ERROR: gcloud CLI not installed. Run: brew install google-cloud-sdk"; exit 1; }

: "${OPENAI_API_KEY:?ERROR: Set OPENAI_API_KEY environment variable}"
: "${MILVUS_URI:?ERROR: Set MILVUS_URI environment variable}"
: "${MILVUS_TOKEN:?ERROR: Set MILVUS_TOKEN environment variable}"

# ------- Step 1: Enable APIs -------
echo "[1/6] Enabling required GCP APIs..."
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com \
  --project "$PROJECT_ID" --quiet

# ------- Step 2: Create Artifact Registry -------
echo "[2/6] Creating Artifact Registry repository..."
gcloud artifacts repositories create "$REPO_NAME" \
  --repository-format=docker \
  --location="$REGION" \
  --project "$PROJECT_ID" \
  --quiet 2>/dev/null || echo "  (repository already exists)"

# ------- Step 3: Build & Push Container (in the cloud, no local Docker!) -------
echo "[3/6] Building container image with Cloud Build (this takes 3-5 minutes)..."
gcloud builds submit \
  --tag "${IMAGE}:latest" \
  --project "$PROJECT_ID" \
  --quiet

# ------- Step 4: Create Secrets -------
echo "[4/6] Creating secrets in Secret Manager..."
_create_secret() {
  local name="$1" value="$2"
  gcloud secrets create "$name" --project "$PROJECT_ID" --quiet 2>/dev/null || true
  echo -n "$value" | gcloud secrets versions add "$name" --data-file=- --project "$PROJECT_ID" --quiet
}

_create_secret "${SERVICE_NAME}-openai-key" "$OPENAI_API_KEY"
_create_secret "${SERVICE_NAME}-milvus-uri" "$MILVUS_URI"
_create_secret "${SERVICE_NAME}-milvus-token" "$MILVUS_TOKEN"

# ------- Step 5: Deploy to Cloud Run -------
echo "[5/6] Deploying to Cloud Run..."
gcloud run deploy "$SERVICE_NAME" \
  --image "${IMAGE}:latest" \
  --platform managed \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --port 8000 \
  --cpu 1 \
  --memory 1Gi \
  --min-instances 0 \
  --max-instances 3 \
  --allow-unauthenticated \
  --set-env-vars "APP_ENV=qa" \
  --set-secrets "OPENAI_API_KEY=${SERVICE_NAME}-openai-key:latest,MILVUS_URI=${SERVICE_NAME}-milvus-uri:latest,MILVUS_TOKEN=${SERVICE_NAME}-milvus-token:latest" \
  --quiet

# ------- Step 6: Get URL -------
echo "[6/6] Getting service URL..."
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --format "value(status.url)")

echo ""
echo "============================================"
echo "  Deployment Complete!"
echo "============================================"
echo "  Service URL:  $SERVICE_URL"
echo "  Health:       $SERVICE_URL/api/health"
echo "  API Docs:     $SERVICE_URL/docs"
echo ""
echo "  View logs:    gcloud run services logs read $SERVICE_NAME --region $REGION"
echo "  Delete:       ./infra/gcp/teardown.sh"
echo "============================================"
