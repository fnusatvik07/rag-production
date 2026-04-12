#!/usr/bin/env bash
# Tear down Azure DEV environment — deletes the entire resource group
set -euo pipefail

RESOURCE_GROUP="${AZURE_RESOURCE_GROUP:-documind-dev-rg}"

echo "Deleting resource group '$RESOURCE_GROUP' and ALL resources in it..."
echo "Press Ctrl+C within 5 seconds to cancel."
sleep 5

az group delete --name "$RESOURCE_GROUP" --yes --no-wait
echo "Deletion started (runs in background). Resources will be removed within ~5 minutes."
