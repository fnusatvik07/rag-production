# Branch 13: Secrets Management

**Environment:** STAGING
**Previous Branch:** `12-monitoring`
**Next Branch:** `14-cloud-deployment`

---

## What Changed From Branch 12

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/secrets.py` | **NEW** - Pluggable secrets backends: env, file (Docker/K8s), vault (HashiCorp) |
| `src/rag_pipeline/config.py` | Added `secrets_backend` setting + `load_secrets()` method |
| `tests/unit/test_secrets.py` | **NEW** - Tests for all three backends + factory |
| `.env.example` | Added SECRETS_BACKEND, SECRETS_DIR, VAULT_ADDR, VAULT_TOKEN |
| `infra/aws/main.tf` | **NEW** - AWS Terraform: VPC + ECS Fargate + ALB + ECR + Secrets Manager |
| `infra/aws/deploy.sh` | **NEW** - AWS CLI deploy script |
| `infra/aws/teardown.sh` | **NEW** - Terraform destroy wrapper |
| `infra/aws/env/staging.tfvars` | **NEW** - Staging: 512 CPU, 1 GB RAM, 1 task |
| `infra/aws/env/prod.tfvars` | **NEW** - Prod: 1024 CPU, 2 GB RAM, 2 tasks |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 13-secrets-management
uv sync

lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

---

## Try It

### 1. Look at the three secrets backends

Open `src/rag_pipeline/secrets.py`. There are three classes - `EnvSecretsBackend`, `FileSecretsBackend`, and `VaultSecretsBackend` - all implementing the same `SecretsBackend` abstract base class. The factory function `get_secrets_backend()` picks one based on the `SECRETS_BACKEND` env var.

### 2. Run the secrets tests

```bash
uv run pytest tests/unit/test_secrets.py -v
```

All 12 tests pass. They cover env lookups, file-based secrets with fallback to env, the vault backend falling back when `hvac` is not installed, and the factory function returning the right backend.

### 3. Start the server with the default (env) backend

```bash
SECRETS_BACKEND=env uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

Check the startup logs - you will see `secrets_backend_initialized backend=env`.

### 4. Try the file backend with Docker-style mounted secrets

In a new terminal:

```bash
mkdir -p /tmp/test-secrets
echo "sk-test-fake-key" > /tmp/test-secrets/openai_api_key

SECRETS_BACKEND=file SECRETS_DIR=/tmp/test-secrets \
  uv run python -c "
from rag_pipeline.secrets import get_secrets_backend
backend = get_secrets_backend()
val = backend.get_secret('OPENAI_API_KEY')
print(f'Got secret from file: {val}')
"
```

The file backend reads `/tmp/test-secrets/openai_api_key` (lowercased key name) and returns the value. In Docker or Kubernetes, secrets are mounted as files under `/run/secrets/` - same mechanism.

```bash
rm -rf /tmp/test-secrets
```

### 5. Verify config.load_secrets() overrides settings from the backend

```bash
uv run python -c "
from rag_pipeline.config import Settings
s = Settings.from_env()
print(f'Before load_secrets: openai_api_key = {s.openai_api_key!r}')
s.load_secrets()
print(f'After load_secrets: openai_api_key = {s.openai_api_key!r}')
print('Fields overridden by secrets backend: OPENAI_API_KEY, MILVUS_TOKEN, JWT_SECRET, LANGSMITH_API_KEY')
"
```

`load_secrets()` reads each sensitive field from whatever backend is active and overrides the in-memory settings. This means the same code works whether secrets come from `.env`, mounted files, or Vault.

### 6. Inspect the AWS Terraform infrastructure

```bash
grep "^resource" infra/aws/main.tf
```

You will see resources for VPC, subnets, internet gateway, security groups, ECR repository, Secrets Manager, ECS cluster, task definition, load balancer, and ECS service. This is the full staging infrastructure defined as code.

### 7. Compare staging vs prod sizing

```bash
diff infra/aws/env/staging.tfvars infra/aws/env/prod.tfvars
```

Staging gets 512 CPU units (0.5 vCPU), 1024 MB RAM, 1 task. Prod gets 1024 CPU (1 vCPU), 2048 MB RAM, 2 tasks. Same Terraform code, different variables.

---

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 - the app works exactly as before. The secrets backend is transparent to the frontend and API layer.

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Summary

This branch adds a pluggable secrets backend so the same application code works across environments - `.env` for dev, mounted files for Docker/Kubernetes, HashiCorp Vault for production. The `load_secrets()` method on Settings overrides sensitive fields from whatever backend is active, keeping plaintext secrets out of deployed environments.

**Next:** `git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 14-cloud-deployment`
