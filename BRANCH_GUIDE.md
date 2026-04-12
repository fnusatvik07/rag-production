# Branch 16: Production Hardening + PROD Deployment (AWS)

**Environment:** PROD
**Previous Branch:** `15-llm-fallback-and-retry`
**Next Branch:** None — this is the final branch!
**DEPLOY CHECKPOINT: Deploy PROD to AWS ECS Fargate**

---

## What Changed From Branch 15

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/streaming.py` | **NEW** — SSE streaming for real-time token delivery |
| `src/rag_pipeline/cache.py` | **NEW** — Semantic query cache (cosine similarity, LRU, TTL) |
| `src/rag_pipeline/queue.py` | **NEW** — Async ingestion queue (background thread, job tracking) |
| `src/rag_pipeline/api.py` | Added `/chat/stream`, `/cache/stats`, `/cache/clear`, `/ingestion/jobs` endpoints |
| `src/rag_pipeline/config.py` | Added `cache_enabled`, `cache_max_size`, `cache_ttl_seconds`, `async_ingestion` |
| `.github/workflows/deploy-prod.yml` | **NEW** — Production deploy with confirmation gate + CI check |
| `infra/terraform/deploy.sh` | **NEW** — Terraform + Docker + ECS deploy script |
| `tests/unit/test_streaming.py` | **NEW** — SSE format and token delivery tests |
| `tests/unit/test_cache.py` | **NEW** — 14 tests for semantic cache |
| `tests/unit/test_queue.py` | **NEW** — 9 tests for ingestion queue |

---

## Commands to Run

```bash
# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 1. Switch to this branch
git checkout 16-production-hardening
uv sync

# 2. See all changes in this branch
git diff 15-llm-fallback-and-retry..16-production-hardening --stat
```

### SSE Streaming Demo

```bash
# Start the server
uv run uvicorn rag_pipeline.api:app --port 8000 --reload

# Stream a response (tokens arrive in real-time)
curl -N http://localhost:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Explain what this document covers"}'
```

Tokens arrive one by one:
```
data: {"token": "The"}

data: {"token": " document"}

data: {"token": " covers"}

data: {"token": " the"}

...

data: {"done": true, "model": "gpt-4o-mini", "provider": "openai"}
```

```bash
# Show the streaming code
cat src/rag_pipeline/streaming.py
```

> "SSE (Server-Sent Events) delivers tokens as they are generated. The user sees the answer building in real-time instead of waiting 3-5 seconds for the full response. Same pattern ChatGPT uses."

### Semantic Cache Demo

```bash
# Ask a question
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is machine learning?"}'
# Takes ~2 seconds (LLM call)

# Ask the SAME question again
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is machine learning?"}'
# Instant response! (cache hit)

# Ask a SIMILAR question (cosine similarity > 0.95)
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Explain machine learning to me"}'
# Also cached! Semantic similarity matches even with different wording

# Check cache stats
curl http://localhost:8000/api/v1/cache/stats | python -m json.tool
```

```bash
cat src/rag_pipeline/cache.py
```

> "Traditional caches match exact strings. The semantic cache matches by MEANING — 'What is ML?' and 'Explain ML' hit the same cache entry. This saves LLM costs and improves latency."

### Async Ingestion Queue Demo

```bash
# Upload a document (returns immediately)
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@uploads/sample.pdf"
# Returns: {"job_id": "a1b2c3d4e5f6", "status": "queued"}

# Check job status
curl http://localhost:8000/api/v1/ingestion/jobs/a1b2c3d4e5f6
# {"status": "processing", "chunks_created": 0}
# ... wait ...
# {"status": "completed", "chunks_created": 42}

# List all jobs
curl http://localhost:8000/api/v1/ingestion/jobs | python -m json.tool
```

```bash
cat src/rag_pipeline/queue.py
```

> "Ingestion is slow (PDF parsing + chunking + embedding). Without a queue, the user waits 30 seconds for the upload to finish. With the async queue, the upload returns immediately with a job ID, and processing happens in the background."

### Production Deploy Workflow

```bash
cat .github/workflows/deploy-prod.yml
```

> "Production deploys require typing 'deploy' to confirm, CI must have passed, and the GitHub environment has an approval gate. Multiple humans must approve before code reaches production."

### Start the Frontend

```bash
# Start the frontend (separate terminal)
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Run all tests (237 total!)

```bash
uv run pytest tests/unit/ tests/integration/ -v
```

### Cleanup

```bash
# Cleanup (before switching branches)
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## DEPLOY PROD TO AWS

### Prerequisites

Same AWS credentials as Branch 13 staging deploy.

### Deploy

```bash
# Option 1: Script
chmod +x infra/terraform/deploy.sh
./infra/terraform/deploy.sh prod

# Option 2: Manual Terraform
cd infra/terraform
terraform init
terraform apply -var-file=env/prod.tfvars

# Build, push, deploy
ECR_URI="$(terraform output -raw ecr_repository_url)"
docker build -t "${ECR_URI}:latest" ../..
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin "${ECR_URI%%/*}"
docker push "${ECR_URI}:latest"

aws ecs update-service --cluster documind-prod --service documind --force-new-deployment
aws ecs wait services-stable --cluster documind-prod --services documind

# Option 3: GitHub Actions (recommended for real prod)
# Go to GitHub → Actions → Deploy to Production → Run workflow → type "deploy"
```

### Verify production

```bash
ALB_URL="$(terraform output -raw alb_dns_name)"
curl "http://${ALB_URL}/api/health" | python -m json.tool
curl -N "http://${ALB_URL}/api/v1/chat/stream" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello from production!"}'
```

### AWS Cleanup

```bash
cd infra/terraform
terraform destroy -var-file=env/prod.tfvars
```

---

## The Final Architecture

```
User → ALB (HTTPS) → ECS Fargate (2 tasks)
                        ├── FastAPI + Uvicorn
                        ├── Auth (JWT/API Key)
                        ├── Guardrails (injection/PII)
                        ├── Semantic Cache (in-memory)
                        ├── RAG Pipeline
                        │   ├── Embedder (OpenAI ada-002)
                        │   ├── Vector Store (Zilliz Cloud)
                        │   └── Generator (FallbackChain: OpenAI → Anthropic → Local)
                        ├── Async Queue (background ingestion)
                        ├── SSE Streaming
                        ├── Prometheus Metrics (/metrics)
                        └── LangSmith Tracing
```

---

## Teaching Summary

> "This is it. The project started with a prototype that had zero production features. Now it has: structured logging, 237 tests, pre-commit hooks, Docker, CI/CD, auth, security guardrails, load testing, Prometheus metrics, LangSmith tracing, secrets management, Terraform IaC, multi-provider fallback with circuit breakers, SSE streaming, semantic caching, async ingestion, and production deploy with approval gates. Deployed across 3 clouds: Azure (DEV), GCP (QA), AWS (STAGING + PROD). That is what production-grade looks like."

**This is the final branch. The `main` branch contains all of this merged together.**
