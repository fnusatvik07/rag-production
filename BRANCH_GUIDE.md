# Branch 05: Makefile + DEV Deployment (Azure)

**Environment:** DEV
**Previous Branch:** `04-pre-commit-hooks`
**Next Branch:** `06-docker`
**DEPLOY CHECKPOINT: Deploy DEV to Azure App Service**

---

## What Changed From Branch 04

| File | What Changed |
|------|-------------|
| `Makefile` | **NEW** — One-command setup, test, lint, CI simulation |
| `infra/azure/main.tf` | **NEW** — Terraform for Azure App Service (Python 3.11) |
| `infra/azure/deploy.sh` | **NEW** — Quick 5-step Azure CLI deploy script |
| `infra/azure/teardown.sh` | **NEW** — Resource group cleanup |
| `infra/azure/env/dev.tfvars` | **NEW** — Dev environment config |

---

## Commands to Run

```bash
# 1. Switch to this branch
git checkout 05-makefile
uv sync

# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 2. See what changed
git diff 04-pre-commit-hooks..05-makefile --stat
```

### Show the Makefile

```bash
cat Makefile
```

### Demo one-command workflows

```bash
# Setup from scratch (a new developer joins the team)
make dev
# Installs deps + pre-commit hooks. Done.

# Run all tests
make test

# Run just unit tests (fast)
make test-unit

# Run linter
make lint

# Auto-format code
make format

# Type checking
make typecheck

# Security scan
make security

# Simulate full CI pipeline locally
make ci
# Runs: format → lint → typecheck → security → test
# If this passes, CI will pass too.

# Start the app
make run

# List all available commands
make help
```

> "A new developer clones the repo, runs `make dev`, and they're ready to go. No wiki pages, no 'ask Sarah how to set things up.' One command."

### Start the Frontend

```bash
# Start the frontend (separate terminal)
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Cleanup

```bash
# Cleanup (before switching branches)
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## DEPLOY DEV TO AZURE

This is the first deployment checkpoint. The DEV branches (00-05) are complete.

### Prerequisites

```bash
# Install Azure CLI
brew install azure-cli

# Login to Azure
az login

# Select the target subscription
az account list --output table
az account set --subscription "<subscription-id>"

# Set the API keys
export OPENAI_API_KEY="your-key-here"  # pragma: allowlist secret
export MILVUS_URI="https://your-cluster.zilliz.com"
export MILVUS_TOKEN="your-token-here"
```

### Deploy with the script (fast path)

```bash
chmod +x infra/azure/deploy.sh
./infra/azure/deploy.sh
```

This runs 5 steps:
1. Creates resource group `documind-dev-rg`
2. Generates `requirements.txt` from uv
3. Deploys to Azure App Service via `az webapp up`
4. Configures startup command (uvicorn)
5. Sets environment variables (API keys)

Output:
```
============================================
  Deployment Complete!
============================================
  App URL:    https://documind-dev.azurewebsites.net
  Health:     https://documind-dev.azurewebsites.net/api/health
  API Docs:   https://documind-dev.azurewebsites.net/docs
============================================
```

### Deploy with Terraform (IaC path)

```bash
cd infra/azure
terraform init
terraform plan -var-file=env/dev.tfvars
terraform apply -var-file=env/dev.tfvars

# Then set secrets manually:
az webapp config appsettings set \
  --name documind-dev \
  --resource-group documind-dev-rg \
  --settings \
    OPENAI_API_KEY="$OPENAI_API_KEY" \
    MILVUS_URI="$MILVUS_URI" \
    MILVUS_TOKEN="$MILVUS_TOKEN"
```

### Verify the deployment

```bash
# Health check
curl https://documind-dev.azurewebsites.net/api/health | python -m json.tool

# View logs
az webapp log tail --name documind-dev --resource-group documind-dev-rg
```

### Cleanup after class

```bash
./infra/azure/teardown.sh
# Deletes the entire resource group and all resources
```

---

## Why Azure App Service for DEV?

| Feature | Why It Suits DEV |
|---|---|
| No Docker needed | Branch 05 does not have a Dockerfile yet (that comes in Branch 06) |
| Auto-deploys from source | Just zip and push Python code |
| B1 plan ~$13/month | Cheap, can delete after demo |
| Built-in logging | `az webapp log tail` — instant visibility |
| SSL included | Free HTTPS on *.azurewebsites.net |

---

## Teaching Summary

> "A Makefile gives your team one-command workflows: `make dev` to set up, `make ci` to validate, `make run` to start. No tribal knowledge needed."
>
> "And look — the DEV environment is now deployed to Azure. Real URL, real HTTPS, real cloud. The app that was running locally is now accessible to anyone on the internet."

**Next:** `git checkout 06-docker` — Multi-stage Dockerfile and docker-compose.
