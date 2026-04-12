#!/usr/bin/env bash
# ============================================================================
# DocuMind DEV — Quick Deploy to Azure App Service
# ============================================================================
#
# This is the FAST path (no Terraform). For IaC, use main.tf instead.
#
# Prerequisites:
#   1. Azure CLI:    brew install azure-cli  (or https://aka.ms/installazurecli)
#   2. Login:        az login
#   3. Set sub:      az account set --subscription <your-subscription-id>
#   4. Env vars:     OPENAI_API_KEY, MILVUS_URI, MILVUS_TOKEN must be set
#
# Usage:
#   chmod +x infra/azure/deploy.sh
#   ./infra/azure/deploy.sh
#
# Teardown:
#   ./infra/azure/teardown.sh
# ============================================================================
set -euo pipefail

APP_NAME="${AZURE_APP_NAME:-documind-dev}"
RESOURCE_GROUP="${AZURE_RESOURCE_GROUP:-documind-dev-rg}"
LOCATION="${AZURE_LOCATION:-eastus}"
RUNTIME="PYTHON:3.11"
SKU="B1"

echo "============================================"
echo "  DocuMind DEV -> Azure App Service"
echo "============================================"
echo "  App:       $APP_NAME"
echo "  RG:        $RESOURCE_GROUP"
echo "  Location:  $LOCATION"
echo "============================================"
echo ""

# ------- Pre-flight checks -------
command -v az >/dev/null 2>&1 || { echo "ERROR: Azure CLI not installed. Run: brew install azure-cli"; exit 1; }
az account show >/dev/null 2>&1 || { echo "ERROR: Not logged in. Run: az login"; exit 1; }

: "${OPENAI_API_KEY:?ERROR: Set OPENAI_API_KEY environment variable}"
: "${MILVUS_URI:?ERROR: Set MILVUS_URI environment variable}"
: "${MILVUS_TOKEN:?ERROR: Set MILVUS_TOKEN environment variable}"

# ------- Step 1: Resource Group -------
echo "[1/5] Creating resource group '$RESOURCE_GROUP' in '$LOCATION'..."
az group create \
  --name "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --output none

# ------- Step 2: Generate requirements.txt -------
echo "[2/5] Generating requirements.txt from uv..."
# Azure Oryx build system needs requirements.txt
uv export --no-hashes --no-dev --no-emit-project -o requirements.txt
# Also need to ensure the app itself is installable
echo "-e ." >> requirements.txt

# ------- Step 3: Deploy App Service -------
echo "[3/5] Deploying to Azure App Service (this takes 2-3 minutes)..."
az webapp up \
  --name "$APP_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --runtime "$RUNTIME" \
  --sku "$SKU" \
  --location "$LOCATION"

# ------- Step 4: Configure Startup -------
echo "[4/5] Configuring startup command..."
az webapp config set \
  --resource-group "$RESOURCE_GROUP" \
  --name "$APP_NAME" \
  --startup-file "python -m uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000" \
  --output none

# ------- Step 5: Set Secrets -------
echo "[5/5] Setting environment variables..."
az webapp config appsettings set \
  --resource-group "$RESOURCE_GROUP" \
  --name "$APP_NAME" \
  --settings \
    APP_ENV=dev \
    OPENAI_API_KEY="$OPENAI_API_KEY" \
    MILVUS_URI="$MILVUS_URI" \
    MILVUS_TOKEN="$MILVUS_TOKEN" \
  --output none

# ------- Cleanup temp file -------
rm -f requirements.txt

# ------- Done -------
APP_URL="https://${APP_NAME}.azurewebsites.net"
echo ""
echo "============================================"
echo "  Deployment Complete!"
echo "============================================"
echo "  App URL:    $APP_URL"
echo "  Health:     $APP_URL/api/health"
echo "  API Docs:   $APP_URL/docs"
echo ""
echo "  View logs:  az webapp log tail --name $APP_NAME --resource-group $RESOURCE_GROUP"
echo "  SSH into:   az webapp ssh --name $APP_NAME --resource-group $RESOURCE_GROUP"
echo "  Delete:     ./infra/azure/teardown.sh"
echo "============================================"
