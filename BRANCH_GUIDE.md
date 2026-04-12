# Branch 13: Secrets Management + STAGING Deployment (AWS)

**Environment:** STAGING
**Previous Branch:** `12-monitoring`
**Next Branch:** `14-cloud-deployment`
**DEPLOY CHECKPOINT: Deploy STAGING to AWS ECS Fargate**

---

## What Changed From Branch 12

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/secrets.py` | **NEW** — Pluggable secrets backends: env, file, vault |
| `src/rag_pipeline/config.py` | Added `secrets_backend`, `secrets_file_path`, `vault_url`, `vault_token` settings |
| `tests/unit/test_secrets.py` | **NEW** — Tests for all three backends |
| `.env.example` | Added SECRETS_BACKEND, VAULT_URL, VAULT_TOKEN |
| `infra/aws/main.tf` | **NEW** — Full AWS Terraform: VPC + ECS Fargate + ALB + ECR + Secrets Manager |
| `infra/aws/deploy.sh` | **NEW** — AWS CLI deploy script |
| `infra/aws/teardown.sh` | **NEW** — Terraform destroy wrapper |
| `infra/aws/env/staging.tfvars` | **NEW** — Staging: 512 CPU, 1GB RAM, 1 task |
| `infra/aws/env/prod.tfvars` | **NEW** — Prod: 1024 CPU, 2GB RAM, 2 tasks |

---

## Commands to Run

```bash
# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 1. Switch to this branch
git checkout 13-secrets-management
uv sync

# 2. Show the secrets module
cat src/rag_pipeline/secrets.py
```

### Show the three backends

```python
# Backend 1: Environment variables (default, good for dev/containers)
SECRETS_BACKEND=env
# Reads from os.environ — simplest, works everywhere

# Backend 2: File (good for dev, Docker secrets)
SECRETS_BACKEND=file
SECRETS_FILE_PATH=.env.secrets
# Reads from a JSON or .env file — NOT committed to git

# Backend 3: HashiCorp Vault (production)
SECRETS_BACKEND=vault
VAULT_URL=https://vault.company.com
VAULT_TOKEN=hvs.xxx  # pragma: allowlist secret
# Reads from Vault API — encrypted, audited, rotatable
```

### Demo each backend

```bash
# Backend 1: env (the default approach)
SECRETS_BACKEND=env uv run uvicorn rag_pipeline.api:app --port 8000

# Backend 2: file
echo '{"OPENAI_API_KEY":"your-key","MILVUS_URI":"your-uri","MILVUS_TOKEN":"your-token"}' > .secrets.json  # pragma: allowlist secret
SECRETS_BACKEND=file SECRETS_FILE_PATH=.secrets.json uv run uvicorn rag_pipeline.api:app --port 8000
rm .secrets.json

# Backend 3: vault (needs a running Vault server)
# For demo, start a dev Vault:
# vault server -dev
# vault kv put secret/documind OPENAI_API_KEY=sk-...  # pragma: allowlist secret
```

### Start the Frontend

```bash
# Start the frontend (separate terminal)
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Run tests

```bash
uv run pytest tests/unit/test_secrets.py -v
```

### Cleanup

```bash
# Cleanup (before switching branches)
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## DEPLOY STAGING TO AWS

The STAGING branches (11-13) are complete. Time to deploy to AWS ECS Fargate.

### Prerequisites

```bash
# Install AWS CLI + Terraform
brew install awscli terraform

# Configure AWS credentials
aws configure
# AWS Access Key ID: AKIA...
# AWS Secret Access Key: ...
# Default region: us-east-1
# Default output format: json

# Verify
aws sts get-caller-identity

# Set env vars
export OPENAI_API_KEY="your-key-here"  # pragma: allowlist secret
export MILVUS_URI="https://your-cluster.zilliz.com"
export MILVUS_TOKEN="your-token-here"  # pragma: allowlist secret
```

### Deploy with Terraform (recommended)

```bash
cd infra/aws
terraform init
terraform plan -var-file=env/staging.tfvars
terraform apply -var-file=env/staging.tfvars

# Note the outputs:
# alb_dns_name = "documind-staging-123456.us-east-1.elb.amazonaws.com"
# ecr_repository_url = "123456789.dkr.ecr.us-east-1.amazonaws.com/documind-staging"
```

### Build and push Docker image

```bash
# Login to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin 123456789.dkr.ecr.us-east-1.amazonaws.com

# Build and push
docker build -t 123456789.dkr.ecr.us-east-1.amazonaws.com/documind-staging:latest .
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/documind-staging:latest

# Store secrets
aws secretsmanager put-secret-value \
  --secret-id documind-staging/app-secrets \
  --secret-string "{\"OPENAI_API_KEY\":\"$OPENAI_API_KEY\",\"MILVUS_URI\":\"$MILVUS_URI\",\"MILVUS_TOKEN\":\"$MILVUS_TOKEN\"}"

# Force new deployment
aws ecs update-service --cluster documind-staging --service documind --force-new-deployment
aws ecs wait services-stable --cluster documind-staging --services documind
```

### Verify

```bash
curl http://documind-staging-123456.us-east-1.elb.amazonaws.com/api/health
```

### AWS Cleanup

```bash
cd infra/aws
terraform destroy -var-file=env/staging.tfvars
```

---

## Why Pluggable Secrets?

| Environment | Backend | Why |
|-------------|---------|-----|
| **Dev** | `env` | Simple, `.env` file loaded by pydantic-settings |
| **Docker** | `file` | Mount secrets as files (Docker secrets, K8s secrets) |
| **Staging/Prod** | `vault` or cloud | Encrypted, audited, auto-rotatable, centralized |

> "Secrets in `.env` is fine for dev. But in production, encryption at rest, audit logs, and the ability to rotate keys without redeploying are essential."

---

## Teaching Summary

> "Secrets management is about layers. Dev uses env vars, staging uses cloud secret managers (AWS Secrets Manager), prod uses Vault with auto-rotation. The pluggable backend pattern means the same code works everywhere — just change `SECRETS_BACKEND`."

**Next:** `git checkout 14-cloud-deployment` — Terraform IaC, Render config, staging CD pipeline.
