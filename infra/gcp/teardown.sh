#!/usr/bin/env bash
# Tear down GCP QA environment
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?ERROR: Set GCP_PROJECT_ID}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="${GCP_SERVICE_NAME:-documind-qa}"

echo "Tearing down GCP QA environment..."
echo "Press Ctrl+C within 5 seconds to cancel."
sleep 5

echo "[1/3] Deleting Cloud Run service..."
gcloud run services delete "$SERVICE_NAME" \
  --region "$REGION" --project "$PROJECT_ID" --quiet 2>/dev/null || true

echo "[2/3] Deleting Artifact Registry..."
gcloud artifacts repositories delete "$SERVICE_NAME" \
  --location "$REGION" --project "$PROJECT_ID" --quiet 2>/dev/null || true

echo "[3/3] Deleting secrets..."
for secret in "${SERVICE_NAME}-openai-key" "${SERVICE_NAME}-milvus-uri" "${SERVICE_NAME}-milvus-token"; do
  gcloud secrets delete "$secret" --project "$PROJECT_ID" --quiet 2>/dev/null || true
done

echo "QA environment torn down."
