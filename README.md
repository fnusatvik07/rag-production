# DocuMind - RAG to Production

A full-stack Retrieval-Augmented Generation application taken from prototype to production-ready through 16 incremental branches. Each branch adds one production concern - config validation, logging, testing, Docker, CI/CD, auth, security, monitoring, cloud deployment, and more.

**Stack:** FastAPI + React 19 + TypeScript + OpenAI + Milvus/Zilliz Cloud

---

## Branch Progression

The repo is organized as 16 branches, each building on the previous one. Start from `00-prototype` (raw working app) and follow the `BRANCH_GUIDE.md` on each branch to see what was added and how to test it. `PRODUCTION_CHECKLIST.md` tracks cumulative progress.

### DEV (Branches 00-05)

| Branch | What It Adds |
|--------|-------------|
| `00-prototype` | Working RAG app with zero production features - the starting point |
| `01-config-and-structure` | Pydantic-settings config, Environment enum, custom exceptions, API versioning |
| `02-logging-and-error-handling` | Structured JSON logging (structlog), request ID tracing, global error handlers |
| `03-testing` | Unit + integration + security tests, RAG evaluation suite |
| `04-pre-commit-hooks` | black, ruff, mypy, bandit, detect-secrets |
| `05-makefile` | One-command workflows: `make dev`, `make test`, `make ci` |

### QA (Branches 06-10)

| Branch | What It Adds |
|--------|-------------|
| `06-docker` | Multi-stage Dockerfile, docker-compose, .dockerignore |
| `07-ci-cd` | GitHub Actions CI pipeline (quality + tests + build) |
| `08-auth` | API key auth, JWT tokens, role-based access control |
| `09-security-and-guardrails` | Prompt injection protection, rate limiting, PII detection |
| `10-load-testing` | Locust + k6 load tests, latency benchmarks |

### STAGING (Branches 11-13)

| Branch | What It Adds |
|--------|-------------|
| `11-observability` | Prometheus metrics, LLM cost tracking, /metrics endpoint |
| `12-monitoring` | LangSmith tracing - full trace trees for every LLM call |
| `13-secrets-management` | Pluggable secrets backend (env, file, Vault) |

### PROD (Branches 14-16)

| Branch | What It Adds |
|--------|-------------|
| `14-cloud-deployment` | Terraform IaC, multi-cloud deploy scripts, container registry |
| `15-llm-fallback-and-retry` | Multi-provider fallback (OpenAI -> Anthropic -> local), circuit breaker |
| `16-production-hardening` | SSE streaming, semantic query caching, async ingestion queue |

`main` contains all 16 branches merged - the final production-ready state.

---

## Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- Node.js 18+
- An [OpenAI API key](https://platform.openai.com/api-keys)
- A [Zilliz Cloud](https://cloud.zilliz.com/) cluster (free tier works)

### 1. Clone and install

```bash
git clone https://github.com/fnusatvik07/rag-production.git
cd rag-production
uv sync
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your keys:

```env
OPENAI_API_KEY=sk-your-openai-api-key-here
MILVUS_URI=https://your-cluster.serverless.cloud.zilliz.com
MILVUS_TOKEN=your-zilliz-api-token-here
```

| Variable | Where to find it |
|----------|-----------------|
| `OPENAI_API_KEY` | [OpenAI dashboard](https://platform.openai.com/api-keys) - Create new secret key |
| `MILVUS_URI` | Zilliz Cloud - Your cluster - Connect - Public Endpoint |
| `MILVUS_TOKEN` | Zilliz Cloud - Your cluster - Connect - API Key |

### 3. Run the app

```bash
# Terminal 1 - Backend (port 8000)
uv run uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 - Frontend (port 5173)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

---

## How to Use This Repo

### Walk through branch by branch

```bash
# Start from the prototype
git checkout 00-prototype
cat BRANCH_GUIDE.md     # What's on this branch, how to test it
cat PRODUCTION_CHECKLIST.md  # What's done, what's pending

# Move to the next branch
git checkout 01-config-and-structure
cat BRANCH_GUIDE.md     # What changed, Try It steps
```

Each `BRANCH_GUIDE.md` contains:
- **What This Branch Does** - the problem it solves
- **What Changed** - file-level diff table
- **Try It** - numbered steps with commands and expected output
- **Cleanup** - port cleanup before switching branches

Each `PRODUCTION_CHECKLIST.md` shows cumulative progress:
- Branch 00: 0/51 items checked
- Branch 08: 28/51 items checked
- Branch 16/main: 51/51 items checked

### Jump to a specific topic

Want to see just the auth implementation? `git checkout 08-auth`. Want to see how monitoring was added? `git checkout 12-monitoring`. Each branch is self-contained with its own guide.

---

## Architecture

### RAG Pipeline

```
Document (PDF/TXT/MD)
  -> Extract text (page-by-page for PDFs)
  -> Split into ~500 token chunks (80 token overlap)
  -> Generate embeddings (OpenAI ada-002, 1536 dimensions)
  -> Store in Milvus/Zilliz Cloud

User question
  -> Generate 1 embedding for the question
  -> Search Milvus for top-5 similar chunks (cosine similarity)
  -> Send question + retrieved chunks to GPT-4o-mini
  -> Return answer with source citations
```

### Tech Stack

| Component | Technology |
|-----------|-----------|
| LLM | OpenAI GPT-4o-mini |
| Embeddings | OpenAI text-embedding-ada-002 (1536 dim) |
| Vector DB | Milvus / Zilliz Cloud |
| Backend | FastAPI + Uvicorn |
| Frontend | React 19 + TypeScript + Vite + Tailwind CSS |
| Testing | pytest + locust + k6 |
| CI/CD | GitHub Actions |
| IaC | Terraform |
| Monitoring | Prometheus + LangSmith |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/v1/documents` | List uploaded documents |
| `POST` | `/api/v1/documents/upload` | Upload and ingest a document |
| `DELETE` | `/api/v1/documents/{id}` | Delete a document |
| `POST` | `/api/v1/chat` | Ask a question |
| `POST` | `/api/v1/chat/stream` | Ask a question (SSE streaming) |
| `POST` | `/api/v1/suggestions` | Get AI-suggested questions |
| `POST` | `/api/v1/documents/{id}/insights` | AI summary + key topics |
| `GET` | `/api/v1/cache/stats` | Semantic cache statistics |
| `POST` | `/api/v1/cache/clear` | Clear the semantic cache |
| `GET` | `/api/v1/ingestion/jobs` | Async ingestion job status |
| `GET` | `/metrics` | Prometheus metrics |

---

## Project Structure

```
rag-production/
├── src/rag_pipeline/           # Backend
│   ├── config.py               # Pydantic-settings config + Environment enum
│   ├── api.py                  # FastAPI routes (/api/v1/)
│   ├── pipeline.py             # RAG orchestrator
│   ├── middleware.py            # Request ID tracing
│   ├── logging_config.py       # Structured logging (dev: pretty, prod: JSON)
│   ├── exceptions.py           # Custom exception hierarchy
│   ├── auth.py                 # API key + JWT authentication
│   ├── guardrails.py           # Prompt injection + PII detection
│   ├── metrics.py              # Prometheus metrics
│   ├── tracing.py              # LangSmith integration
│   ├── secrets.py              # Pluggable secrets backend
│   ├── streaming.py            # SSE streaming
│   ├── cache.py                # Semantic query cache
│   ├── queue.py                # Async ingestion queue
│   ├── llm/                    # Multi-provider LLM with fallback
│   ├── ingestion/              # Document loading + chunking
│   ├── embedding/              # OpenAI embeddings
│   ├── retrieval/              # Vector similarity search
│   ├── vectorstore/            # Milvus operations
│   └── generation/             # Answer generation
├── frontend/                   # React 19 + TypeScript + Vite
├── tests/
│   ├── unit/                   # Unit tests
│   ├── integration/            # Integration tests
│   ├── e2e/                    # End-to-end tests
│   ├── evals/                  # RAG evaluation suite
│   └── load/                   # Locust + k6 load tests
├── infra/
│   ├── azure/                  # Azure App Service (DEV deploy)
│   ├── gcp/                    # GCP Cloud Run (QA deploy)
│   ├── aws/                    # AWS ECS Fargate (STAGING deploy)
│   └── terraform/              # AWS ECS Fargate (PROD deploy)
├── .github/workflows/          # CI/CD pipelines
├── Makefile                    # One-command workflows
├── Dockerfile                  # Multi-stage production build
├── docker-compose.yml          # Local dev with Milvus
├── BRANCH_GUIDE.md             # Per-branch: what changed, how to test
└── PRODUCTION_CHECKLIST.md     # Per-branch: cumulative progress tracker
```

---

## License

MIT
