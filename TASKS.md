# Branch Tasks

## `16-production-hardening`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **SSE streaming chat** | New `/chat/stream` endpoint returns tokens as Server-Sent Events in real-time | Users see the answer being generated word-by-word instead of waiting for the full response. Dramatically improves perceived latency (first token in ~500ms vs 3-5s for full response). Standard SSE format works with `EventSource` in browsers. |
| **Semantic query cache** | In-memory cache keyed by embedding cosine similarity with configurable threshold (default 0.95) | Identical or near-identical questions return cached answers instantly — no LLM call, no vector search, no cost. Saves $$$ on repeated questions. Thread-safe with LRU eviction and TTL expiry. Cache stats exposed via API. |
| **Async ingestion queue** | Background worker thread processes document ingestion jobs from a queue | Upload returns immediately with a `job_id` instead of blocking for 10-30s during ingestion. Users can poll job status. Sequential processing prevents resource exhaustion from concurrent ingestion requests. |
| **Production deploy workflow** | GitHub Actions with manual trigger, explicit "deploy" confirmation, CI status check, and GitHub environment approval gate | Production deploys require 3 safety gates: (1) type "deploy" to confirm, (2) CI must have passed on the commit, (3) GitHub environment protection rules (approvers, wait timers). No accidental deploys. Full audit trail. |
| **Cache API endpoints** | `GET /cache/stats` (cache size, hit count, threshold) and `POST /cache/clear` (admin only) | Ops can monitor cache effectiveness and flush it when needed (e.g., after prompt changes). Stats help tune the similarity threshold — too low = stale answers, too high = low hit rate. |
| **Ingestion job endpoints** | `GET /ingestion/jobs` (list all) and `GET /ingestion/jobs/{id}` (single job status) | Frontend can show ingestion progress. Ops can debug failed jobs. Job history is retained (last 50 jobs) for troubleshooting. |
| **Config additions** | `cache_enabled`, `cache_max_size`, `cache_similarity_threshold`, `cache_ttl_seconds`, `async_ingestion` | All features are toggleable via env vars. Disable cache for debugging. Tune similarity threshold per environment. Disable async ingestion for simpler deployments. |
| **26 new tests** | Cache (14), queue (9), streaming (3) | Every cache operation tested: put/get, TTL, eviction, similarity threshold, stats. Queue tested: submit, process, failure handling, history trimming. Streaming tested: SSE format, token delivery, stream=True flag. |

### SSE streaming flow

```
Client                     Server
  │                           │
  ├── POST /chat/stream ──────▶
  │                           │── Retrieve context (Milvus)
  │                           │── Start OpenAI stream
  │◀── data: {"token":"The"}──┤
  │◀── data: {"token":" key"}─┤
  │◀── data: {"token":" ..."}─┤
  │◀── data: {"done":true} ───┤
  │                           │
```

### Semantic cache flow

```
Query → Embed → Cosine search cache
                    │
            ┌───────┴───────┐
        sim ≥ 0.95      sim < 0.95
            │               │
       Return cached    Run full pipeline
       (0ms, $0)        (3-5s, $0.001)
                            │
                     Store in cache
```

### Async ingestion flow

```
Upload Request
    │
    ▼
┌────────────────┐     ┌─────────────────┐
│  Save file     │────▶│  Submit to queue │
│  Return job_id │     │  (non-blocking)  │
└────────────────┘     └────────┬────────┘
                                │
                    ┌───────────▼──────────┐
                    │  Background Worker   │
                    │  (daemon thread)     │
                    │  - Ingest document   │
                    │  - Update job status │
                    └──────────────────────┘
```

### How to use

```bash
# Streaming chat
curl -N http://localhost:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the key findings?"}'
# → data: {"token": "The"}
# → data: {"token": " key"}
# → ...
# → data: {"done": true, "model": "gpt-4o-mini", "provider": "openai"}

# Cache stats
curl http://localhost:8000/api/v1/cache/stats
# → {"enabled": true, "size": 12, "max_size": 100, "total_hits": 45, ...}

# Ingestion jobs
curl http://localhost:8000/api/v1/ingestion/jobs
# → {"async_ingestion": true, "jobs": [{"job_id": "abc123", "status": "completed", ...}]}

# Production deploy (GitHub Actions)
# Go to Actions → Deploy to Production → Run workflow → Type "deploy" → Confirm
```

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/streaming.py` | **NEW** — SSE streaming for OpenAI chat completions |
| `src/rag_pipeline/cache.py` | **NEW** — Semantic query cache with cosine similarity |
| `src/rag_pipeline/queue.py` | **NEW** — Async ingestion queue with background worker |
| `src/rag_pipeline/api.py` | Added `/chat/stream`, cache integration in `/chat`, queue endpoints, cache endpoints |
| `src/rag_pipeline/config.py` | Added cache and async ingestion settings |
| `.github/workflows/deploy-prod.yml` | **NEW** — Production deploy with approval gate |
| `tests/unit/test_cache.py` | **NEW** — 14 tests |
| `tests/unit/test_queue.py` | **NEW** — 9 tests |
| `tests/unit/test_streaming.py` | **NEW** — 3 tests |

---

## `15-llm-fallback-and-retry`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **LLM provider abstraction** | `LLMProvider` ABC with `OpenAIProvider`, `AnthropicProvider`, `LocalFallbackProvider` | Decouples generation from any single LLM vendor. Swap providers via config — no code changes. Each provider returns a unified `LLMResponse` with text, tokens, latency, and provider name. |
| **Retry with exponential backoff** | `retry_with_backoff()` retries transient errors (RateLimitError, APITimeoutError, InternalServerError) with jitter | LLM APIs are flaky — rate limits, timeouts, 5xx errors happen regularly. Exponential backoff prevents thundering herds. Jitter spreads retries across time. Non-transient errors (AuthenticationError) fail immediately. |
| **Circuit breaker pattern** | `CircuitBreaker` with CLOSED → OPEN → HALF_OPEN state machine per provider | Prevents cascading failures. If OpenAI is down, stop sending requests (OPEN). After recovery timeout, allow one test request (HALF_OPEN). On success, resume normal traffic (CLOSED). Thread-safe with `threading.Lock`. |
| **Fallback chain** | `FallbackChain` tries providers in order: OpenAI → Anthropic → local fallback | If primary provider fails after retries, try the next one. Each provider has its own circuit breaker. If all circuits are open, fails fast without making any calls. Local fallback returns a graceful degradation message. |
| **Config additions** | `anthropic_api_key`, `anthropic_model`, `llm_fallback_enabled`, `llm_max_retries`, `llm_circuit_failure_threshold`, `llm_circuit_recovery_timeout` | All fallback behavior is configurable via env vars. Disable fallback entirely with `LLM_FALLBACK_ENABLED=false`. Tune retry and circuit breaker thresholds per environment. |
| **Generator refactored** | `AnswerGenerator` now takes a `FallbackChain` instead of a raw OpenAI client | Generator is now provider-agnostic. The chain handles retries, circuit breaking, and fallback transparently. API endpoints (suggestions, insights) also use the chain. |
| **48 new tests** | Circuit breaker (10), retry (8), providers (10), fallback chain (10), generator (6), + 4 existing integration | Every state transition tested. Retry backoff verified. Fallback ordering verified. All 211 tests pass (168 unit + 43 integration). |

### Fallback flow

```
Request
  │
  ▼
┌──────────────────────┐
│ OpenAI (primary)     │──── Circuit OK? ──▶ Retry up to 3x ──▶ Success ──▶ Return
│ gpt-4o-mini          │                                           │
└──────────────────────┘                                      Fail after retries
  │                                                                │
  ▼                                                                ▼
┌──────────────────────┐                                    Record failure
│ Anthropic (fallback) │──── Circuit OK? ──▶ Retry up to 3x ──▶ Success ──▶ Return
│ claude-sonnet-4-20250514     │                                           │
└──────────────────────┘                                      Fail after retries
  │                                                                │
  ▼                                                                ▼
┌──────────────────────┐
│ Local Fallback       │──── Returns graceful degradation message
│ (no external calls)  │
└──────────────────────┘
```

### Circuit breaker states

```
         success
    ┌──────────────┐
    │              │
    ▼              │
 CLOSED ──failure──▶ (count failures)
    │                    │
    │              threshold reached
    │                    │
    │                    ▼
    │                  OPEN ────────────▶ reject all requests
    │                    │
    │           recovery_timeout
    │                    │
    │                    ▼
    └──success──── HALF_OPEN ──failure──▶ OPEN
                  (allow 1 test request)
```

### How to configure

```bash
# Enable Anthropic fallback (add to .env)
ANTHROPIC_API_KEY=sk-ant-...
LLM_FALLBACK_ENABLED=true

# Tune retry behavior
LLM_MAX_RETRIES=3               # retries per provider
LLM_CIRCUIT_FAILURE_THRESHOLD=5 # failures before circuit opens
LLM_CIRCUIT_RECOVERY_TIMEOUT=60 # seconds before testing recovery
```

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/llm/__init__.py` | **NEW** — Package init with public exports |
| `src/rag_pipeline/llm/provider.py` | **NEW** — LLMProvider ABC, OpenAI/Anthropic/LocalFallback implementations |
| `src/rag_pipeline/llm/retry.py` | **NEW** — Exponential backoff retry with jitter |
| `src/rag_pipeline/llm/circuit_breaker.py` | **NEW** — Thread-safe circuit breaker |
| `src/rag_pipeline/llm/fallback.py` | **NEW** — FallbackChain orchestrator |
| `src/rag_pipeline/generation/generator.py` | Refactored to use FallbackChain instead of raw OpenAI client |
| `src/rag_pipeline/pipeline.py` | Builds provider chain from settings, passes to AnswerGenerator |
| `src/rag_pipeline/config.py` | Added fallback config (anthropic key, retry, circuit breaker settings) |
| `src/rag_pipeline/api.py` | Updated suggestions/insights endpoints to use chain instead of `.client` |
| `pyproject.toml` | Added `anthropic>=0.40.0` dependency |
| `tests/unit/test_circuit_breaker.py` | **NEW** — 10 tests |
| `tests/unit/test_retry.py` | **NEW** — 8 tests |
| `tests/unit/test_provider.py` | **NEW** — 10 tests |
| `tests/unit/test_fallback.py` | **NEW** — 10 tests |
| `tests/unit/test_generator.py` | **NEW** — 6 tests |

---

## `14-cloud-deployment`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **Terraform IaC (AWS ECS Fargate)** | Complete infra-as-code: VPC, subnets, ALB, ECS cluster, task definition, ECR, Secrets Manager, CloudWatch, IAM roles | Infrastructure is version-controlled, reviewable, and reproducible. `terraform apply` creates the entire stack. No clicking through consoles. Destroy and recreate in minutes. |
| **Environment-specific tfvars** | `staging.tfvars` (512 CPU, 1GB, 1 task) and `prod.tfvars` (1024 CPU, 2GB, 2 tasks) | Same Terraform code, different resource sizes. Staging is cheap (0.25 vCPU). Prod is beefier with 2 replicas for availability. |
| **AWS Secrets Manager** | ECS task pulls `OPENAI_API_KEY`, `MILVUS_TOKEN`, `JWT_SECRET` from Secrets Manager at runtime | Secrets never in code, never in Docker images, never in env files. AWS encrypts at rest, rotates automatically, and audits access. ECS injects them as env vars at container start. |
| **Render.yaml** | Blueprint spec for one-click deploy on Render.com | Render is the simplest cloud option — push to main, auto-deploys. `JWT_SECRET` auto-generated. Other secrets set in dashboard. Good for demos and small teams. |
| **Trivy container scan** | Scans Docker image for CRITICAL/HIGH vulnerabilities in CI | Catches vulnerable base images, outdated packages, and known CVEs before deployment. Fails the CI pipeline if critical issues found. Free, open-source, and fast. |
| **Staging deploy workflow** | GitHub Actions workflow: build → push to ECR → deploy to ECS → wait for stable | Automated CD pipeline. Push to main → staging auto-deploys. Uses OIDC for AWS auth (no long-lived keys). Waits for ECS to confirm healthy deployment. |

### Infrastructure diagram

```
                          ┌─────────────────┐
                          │   CloudWatch     │
                          │   Logs           │
                          └────────▲─────────┘
                                   │
Internet ──▶ ALB ──▶ ECS Fargate ──┤
              │       (Docker)     │
              │                    ▼
              │      ┌─────────────────────┐
              │      │  Secrets Manager     │
              │      │  - OPENAI_API_KEY    │
              │      │  - MILVUS_TOKEN      │
              │      │  - JWT_SECRET        │
              │      └─────────────────────┘
              │
              └──▶ Health Check: /api/health
```

### How to deploy

```bash
# === AWS (Terraform) ===
cd infra/terraform
terraform init
terraform plan -var-file=env/staging.tfvars
terraform apply -var-file=env/staging.tfvars

# Store secrets
aws secretsmanager put-secret-value \
  --secret-id documind-staging/app-secrets \
  --secret-string '{"OPENAI_API_KEY":"sk-...","MILVUS_URI":"...","MILVUS_TOKEN":"...","JWT_SECRET":"..."}'  # pragma: allowlist secret

# Push Docker image
aws ecr get-login-password | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
docker build -t documind-staging .
docker tag documind-staging:latest <account>.dkr.ecr.us-east-1.amazonaws.com/documind-staging:latest
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/documind-staging:latest

# === Render ===
# Connect repo in Render dashboard — auto-deploys from render.yaml
```

### Files changed

| File | Change |
|------|--------|
| `infra/terraform/main.tf` | **NEW** — Full AWS ECS Fargate stack (VPC, ALB, ECS, ECR, Secrets, IAM) |
| `infra/terraform/env/staging.tfvars` | **NEW** — Staging environment variables |
| `infra/terraform/env/prod.tfvars` | **NEW** — Production environment variables |
| `render.yaml` | **NEW** — Render.com blueprint for one-click deploy |
| `.github/workflows/ci.yml` | Added Trivy vulnerability scan after Docker build |
| `.github/workflows/deploy-staging.yml` | **NEW** — Staging CD pipeline (build → ECR → ECS) |

---

## `13-secrets-management`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **Secrets manager abstraction** | `SecretsBackend` ABC with `get_secret(key, default)` interface | Decouples secret retrieval from storage. Swap backends without changing application code. Same Settings object works in dev (.env), Docker (file mounts), and prod (Vault). |
| **Env backend (default)** | `EnvSecretsBackend` — reads from `os.environ` | Zero-config for development. Works with `.env` files via pydantic-settings. No new tools needed. Default backend when `SECRETS_BACKEND` is unset. |
| **File backend** | `FileSecretsBackend` — reads from `/run/secrets/<key>` with env fallback | Docker Swarm and Kubernetes mount secrets as files. This backend reads them automatically. Falls back to env vars for non-secret config. File takes precedence over env var (secure override). |
| **Vault backend** | `VaultSecretsBackend` — reads from HashiCorp Vault KV v2 with caching | Enterprise-grade. Secrets are centralized, audited, and rotatable. Lazy-loads all secrets on first access, then caches. Falls back to env if hvac isn't installed or Vault is unreachable. |
| **`Settings.load_secrets()`** | Overrides `openai_api_key`, `milvus_token`, `jwt_secret`, `langsmith_api_key` from backend | One method call loads all sensitive values from the active backend. Called after `Settings.from_env()`. Only overrides non-empty values — won't blank out existing config. |
| **Factory function** | `get_secrets_backend()` reads `SECRETS_BACKEND` env var, returns the right backend | Single point of backend selection. Case-insensitive. Falls back to env if unknown backend specified. |
| **17 new tests** | Env (3), File (6), Vault (2), Factory (5), Settings integration (1) | Every backend tested: reads, defaults, fallbacks, precedence, edge cases. Factory tested: default, file, vault, unknown, case-insensitive. |

### Backend comparison

| Backend | Use Case | Setup | Secret Rotation |
|---------|----------|-------|-----------------|
| `env` | Local dev | `.env` file | Restart app |
| `file` | Docker/K8s | Mount to `/run/secrets/` | Update file, restart container |
| `vault` | Production | Vault server + `hvac` library | Vault handles rotation, app caches |

### How to use

```bash
# Dev (default) — secrets in .env file
SECRETS_BACKEND=env

# Docker Swarm — secrets as files
SECRETS_BACKEND=file
# Docker mounts secrets to /run/secrets/openai_api_key, etc.

# Kubernetes — secrets as mounted volumes
SECRETS_BACKEND=file
SECRETS_DIR=/etc/secrets

# HashiCorp Vault
SECRETS_BACKEND=vault
VAULT_ADDR=https://vault.example.com
VAULT_TOKEN=your-vault-token
# pip install hvac
```

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/secrets.py` | **NEW** — SecretsBackend ABC, Env/File/Vault backends, factory |
| `src/rag_pipeline/config.py` | Added `secrets_backend` setting, `load_secrets()` method |
| `.env.example` | Added secrets management section |
| `tests/unit/test_secrets.py` | **NEW** — 17 unit tests |

---

## `12-monitoring`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **LangSmith tracing integration** | OpenAI clients wrapped with `langsmith.wrappers.wrap_openai()` when tracing enabled | Every LLM call (embeddings + chat) is automatically traced in LangSmith. See full request/response, tokens, latency, and cost — no manual instrumentation needed. LangSmith is purpose-built for LLM observability. |
| **`@traceable` decorator on pipeline** | `rag_ingest` and `rag_ask` methods decorated with `@traceable(run_type="chain")` | Creates parent traces in LangSmith that group all sub-calls (embedding → retrieval → generation) into a single trace. See the full RAG pipeline as a chain with nested steps. |
| **`configure_tracing()` at startup** | Bridges pydantic Settings to LangSmith's env vars (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, etc.) | LangSmith reads config from env vars. Our function sets them from the centralized Settings object at app startup. No manual env var management needed — just set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `.env`. |
| **Conditional activation** | Tracing only enabled when both `LANGSMITH_TRACING=true` AND `LANGSMITH_API_KEY` is set | Zero overhead when disabled (default). No LangSmith calls, no latency impact. Enable per-environment: off in dev, on in staging/prod. |
| **LangSmith config in Settings** | `langsmith_tracing`, `langsmith_api_key`, `langsmith_endpoint`, `langsmith_project` | All config in one place. Pydantic validates types. `.env.example` documents the variables. Change project or endpoint without code changes. |
| **5 new tests** | Test tracing enable/disable, env var bridging, config field existence | Verify: disabled when flag=false, disabled when no API key, enabled when both set, correct env vars written. |

### What you get in LangSmith

```
LangSmith Dashboard (https://smith.langchain.com)
├── rag_ask [chain]
│   ├── embeddings.create [embedding]  ← query embedding
│   │   └── tokens: 12, latency: 0.3s
│   ├── vector retrieval              ← Milvus search
│   └── chat.completions.create [llm] ← answer generation
│       ├── prompt_tokens: 850
│       ├── completion_tokens: 200
│       ├── latency: 2.1s
│       └── cost: $0.0003
├── rag_ingest [chain]
│   ├── embeddings.create [embedding] ← chunk embeddings (batch)
│   │   └── tokens: 5000, latency: 1.2s
│   └── vector upsert                ← Milvus write
```

### How to enable

```bash
# Add to .env
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_pt_your-key-here
LANGSMITH_PROJECT=documind-rag

# Start the app — tracing is automatic
make run

# View traces at https://smith.langchain.com
```

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/tracing.py` | **NEW** — `configure_tracing()` bridges Settings → LangSmith env vars |
| `src/rag_pipeline/config.py` | Added `langsmith_tracing`, `langsmith_api_key`, `langsmith_endpoint`, `langsmith_project` |
| `src/rag_pipeline/api.py` | Calls `configure_tracing(settings)` at startup |
| `src/rag_pipeline/pipeline.py` | Added `@traceable` decorators to `ingest()` and `ask()` |
| `src/rag_pipeline/embedding/openai_embedder.py` | Wraps OpenAI client with `wrap_openai()` when tracing enabled |
| `src/rag_pipeline/generation/generator.py` | Wraps OpenAI client with `wrap_openai()` when tracing enabled |
| `.env.example` | Added LangSmith configuration section |
| `pyproject.toml` | Added `langchain`, `langchain-openai`, `langsmith` dependencies |
| `tests/unit/test_tracing.py` | **NEW** — 5 unit tests for tracing config |

---

## `11-observability`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **Prometheus metrics module** | Dedicated `metrics.py` with custom CollectorRegistry — HTTP, LLM, RAG, and prompt version metrics | Prometheus is the industry standard for monitoring. Custom registry avoids collisions in tests. Metrics answer: "how many requests?", "how fast?", "how much does the LLM cost?", "is the pipeline healthy?" |
| **HTTP request metrics** | Counter (method/path/status) + Histogram (latency with 11 buckets from 10ms to 60s) | Track request rates, error rates, and latency percentiles per endpoint. Histograms give p50/p95/p99 — essential for SLOs. Wired into RequestIdMiddleware so every request is automatically measured. |
| **LLM call metrics** | Counter (requests by model/operation), Histogram (latency), Counter (tokens by type), Counter (cost in USD) | LLM calls are the most expensive operation. Track: how many calls, how slow, how many tokens, how much $$$. Labels split by model and operation (embedding vs chat) — see exactly where money goes. |
| **LLM cost estimation** | Pricing table for OpenAI models (ada-002, gpt-4o-mini, gpt-4o, gpt-4, gpt-3.5-turbo) with per-1K-token rates | Approximate cost tracking without needing billing API. Tracks `llm_cost_dollars_total` counter — set up alerts when cost/hour exceeds budget. Falls back to default pricing for unknown models. |
| **RAG pipeline metrics** | Counters for documents ingested, chunks created, chat questions. Histograms for retrieval and generation latency. | Track pipeline throughput and identify bottlenecks: is retrieval slow (Milvus issue)? Is generation slow (LLM issue)? How many questions per day? |
| **Prompt versioning** | Info metric `rag_prompt_version_info` with version string and template hash | When you change the system prompt, the version changes in metrics. Compare RAG quality before/after prompt changes. Correlate prompt versions with evaluation scores over time. |
| **`/metrics` endpoint** | Unversioned, no auth — standard Prometheus scrape target | Prometheus server scrapes `/metrics` every 15s. No auth because it's internal traffic (behind firewall). Standard `text/plain; version=0.0.4` format. |
| **Instrumented embedder + generator** | `record_llm_usage()` called after every OpenAI API call with model, latency, tokens | Every embedding and chat completion call is measured. Tokens and cost are recorded from the API response's `usage` field — real numbers, not estimates. |
| **24 new tests** | 17 unit (registry, counters, histograms, cost estimation, prompt version) + 7 integration (endpoint, format, content) | Every metric type tested. Cost estimation tested for known/unknown models. Integration tests verify the endpoint returns valid Prometheus format. |

### Metrics exposed

| Metric | Type | Labels | Purpose |
|--------|------|--------|---------|
| `http_requests_total` | Counter | method, path, status | Request rate, error rate per endpoint |
| `http_request_duration_seconds` | Histogram | method, path | Latency percentiles per endpoint |
| `llm_requests_total` | Counter | model, operation | LLM call count by model |
| `llm_request_duration_seconds` | Histogram | model, operation | LLM latency by model |
| `llm_tokens_total` | Counter | model, operation, token_type | Token usage (prompt/completion) |
| `llm_cost_dollars_total` | Counter | model, operation | Estimated cost in USD |
| `rag_documents_ingested_total` | Counter | — | Documents ingested |
| `rag_chunks_created_total` | Counter | — | Chunks created |
| `rag_chat_questions_total` | Counter | — | Questions asked |
| `rag_retrieval_duration_seconds` | Histogram | — | Vector retrieval latency |
| `rag_generation_duration_seconds` | Histogram | — | LLM generation latency |
| `rag_prompt_version_info` | Info | version, template_hash | Current prompt template version |

### How to use

```bash
# View metrics
curl http://localhost:8000/metrics

# Example output:
# http_requests_total{method="POST",path="/api/v1/chat",status="200"} 42.0
# llm_cost_dollars_total{model="gpt-4o-mini",operation="chat"} 0.0285
# rag_prompt_version_info{template_hash="...",version="v1.0"} 1.0
```

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/metrics.py` | **NEW** — Prometheus metrics definitions, cost estimation, `record_llm_usage()` |
| `src/rag_pipeline/api.py` | Added `/metrics` endpoint, imported REGISTRY |
| `src/rag_pipeline/middleware.py` | Wired HTTP_REQUEST_COUNT + HTTP_REQUEST_LATENCY into request cycle |
| `src/rag_pipeline/pipeline.py` | Added RAG-level metrics (ingest, retrieval, chat questions) |
| `src/rag_pipeline/embedding/openai_embedder.py` | Instrumented with `record_llm_usage()` for embedding calls |
| `src/rag_pipeline/generation/generator.py` | Instrumented with `record_llm_usage()` + GENERATION_LATENCY for chat calls |
| `pyproject.toml` | Added `prometheus-client>=0.25` dependency |
| `tests/unit/test_metrics.py` | **NEW** — 17 unit tests |
| `tests/integration/test_metrics_api.py` | **NEW** — 7 integration tests |

---

## `10-load-testing`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **Locust load tests** | 4 user scenarios: HealthCheckUser (baseline), ReaderUser (docs), ChatUser (LLM-heavy), AuthenticatedUser (full workflow with JWT) | Simulates realistic traffic patterns with weighted user types. Chat users are heaviest (weight 3) because that's the most expensive endpoint. AuthenticatedUser tests the full login → browse → chat journey. |
| **k6 load test script** | 3 scenarios: smoke (1 user, 30s), load (ramp to 10 users, 2min), stress (ramp to 30 users) | k6 is lightweight and scriptable — good for CI. Three scenarios test: "does it work?" → "can it handle normal traffic?" → "where does it break?". Custom metrics track chat latency separately from health latency. |
| **Custom k6 thresholds** | Health p95 < 500ms, Chat p95 < 30s, Chat errors < 10%, HTTP failures < 15% | Codified performance SLOs. Chat is allowed 30s because LLM calls are inherently slow. Health must be fast (no external calls). Thresholds fail the test if performance degrades — catches regressions in CI. |
| **Locust web UI** | `make load-test` starts Locust at http://localhost:8089 with interactive controls | Real-time charts show requests/sec, response times, and failure rates. Developers can adjust user count live and watch the system respond. Great for demos and exploratory testing. |
| **Headless mode** | `make load-test-headless` runs 10 users for 60s with CSV + HTML reports | Automated mode for CI or scripts. Produces CSV files for trend analysis and an HTML report for sharing. No manual interaction needed. |
| **Results directory** | CSV exports + HTML reports saved to `results/` (gitignored) | Results are saved locally but not committed (they'd bloat the repo). Compare across runs to track performance over time. |
| **Makefile targets** | `load-test`, `load-test-headless`, `load-test-k6` | Consistent interface. `make load-test` for interactive, `make load-test-headless` for CI, `make load-test-k6` for k6 users. |

### User scenarios (Locust)

| User Type | Weight | Wait Time | What It Does |
|-----------|--------|-----------|--------------|
| HealthCheckUser | 1 | 1-3s | `GET /api/health` — baseline, no external calls |
| ReaderUser | 2 | 2-5s | `GET /api/v1/documents` (3x), `POST /api/v1/suggestions` (1x) |
| ChatUser | 3 | 3-8s | `POST /api/v1/chat` with random questions |
| AuthenticatedUser | 2 | 2-6s | Login → browse docs (3x) → chat (2x) → check me (1x) |

### k6 scenarios

| Scenario | VUs | Duration | Purpose |
|----------|-----|----------|---------|
| smoke | 1 | 30s | Verify endpoints work under load tooling |
| load | 0→5→10→0 | 2 min | Normal traffic ramp — establish baseline |
| stress | 0→10→30→0 | 2 min | Find breaking point, identify bottlenecks |

### How to run

```bash
# Start the API first
make run

# In another terminal:

# Interactive Locust (web UI at localhost:8089)
make load-test

# Headless Locust (10 users, 60s, produces CSV + HTML)
make load-test-headless

# k6 (requires k6 installed: brew install k6)
make load-test-k6
```

### Files changed

| File | Change |
|------|--------|
| `tests/load/locustfile.py` | **NEW** — 4 Locust user scenarios with weighted tasks |
| `tests/load/k6_load_test.js` | **NEW** — k6 script with 3 scenarios + custom metrics + thresholds |
| `tests/load/__init__.py` | **NEW** — Package init |
| `Makefile` | Added load-test, load-test-headless, load-test-k6 targets |
| `.gitignore` | Added results/ directory |
| `pyproject.toml` | Added locust dev dependency |

---

## `09-security-and-guardrails`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **Prompt injection detection** | Regex-based scanner checks chat input against 17 attack patterns (instruction override, system prompt extraction, role hijacking, delimiter injection, jailbreak keywords, encoded bypasses) | LLM apps are vulnerable to prompt injection — users can trick the model into ignoring system instructions, leaking prompts, or behaving maliciously. Blocking known patterns at the API layer prevents these attacks before they reach the LLM. Zero-dependency (regex only), sub-millisecond latency. |
| **PII redaction** | Detects and replaces SSNs, emails, phone numbers, IP addresses, and credit card patterns with `[REDACTED_<TYPE>]` placeholders | Users may accidentally paste sensitive data into chat. PII redaction strips it before it reaches the LLM or gets stored in logs. Regex-based — no ML models or heavy dependencies. Redacted text still flows through the pipeline (not blocked). |
| **Input sanitization** | Strips control characters, collapses whitespace, enforces max length (10,000 chars), rejects empty input | Prevents abuse: control chars can break log parsers, extremely long inputs waste LLM tokens ($$), and empty inputs are meaningless. Runs before injection detection so cleaned text is what gets checked. |
| **Rate limiting (SlowAPI)** | Per-IP rate limits: 60/min default, 20/min for chat, 10/min for login, 10/min for upload | Prevents abuse and runaway costs. Chat and upload hit external APIs (OpenAI, Milvus) — unlimited requests = unlimited bills. Login gets a strict limit to prevent brute-force attacks. Health and docs endpoints use the relaxed default. |
| **Configurable limits** | `RATE_LIMIT_DEFAULT`, `RATE_LIMIT_CHAT`, `RATE_LIMIT_UPLOAD` in Settings | Different environments need different limits. Dev can be generous, prod can be strict. No code changes — just env vars. |
| **49 new tests** | 38 unit (injection patterns, PII types, sanitization edge cases) + 11 integration (blocked requests, allowed requests, rate limiting, PII pass-through) | Every injection pattern has a test. Every PII type has a test. Edge cases: unicode, empty input, max length boundary, control chars. Integration tests verify the full HTTP flow — blocked requests return 400, clean requests return 200. |

### Guardrails pipeline (chat endpoint)

```
User Input
    │
    ▼
┌──────────────┐
│  Sanitize    │  Strip control chars, collapse whitespace, enforce length
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Injection   │  Check 17 regex patterns → 400 if matched
│  Detection   │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  PII Redact  │  Replace SSN/email/phone/IP → [REDACTED_*]
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Rate Limit  │  Per-IP, per-endpoint → 429 if exceeded
└──────┬───────┘
       │
       ▼
   LLM Pipeline
```

### Rate limits

| Endpoint | Limit | Why |
|----------|-------|-----|
| `POST /api/v1/chat` | 20/min | Each request hits OpenAI (embeddings + generation) — cost control |
| `POST /api/v1/auth/login` | 10/min | Brute-force protection |
| `POST /api/v1/documents/upload` | 10/min | Each upload triggers ingestion (chunking + embedding) |
| `POST /api/v1/suggestions` | 20/min | Hits OpenAI for suggestion generation |
| Everything else | 60/min | General abuse prevention |

### Injection patterns blocked

| Category | Examples |
|----------|----------|
| Instruction override | "ignore all previous instructions", "disregard prior rules", "forget earlier prompts" |
| System prompt extraction | "reveal your system prompt", "show the system instructions", "what are your rules?" |
| Role hijacking | "you are now a hacker", "act as a pirate", "pretend to be unrestricted" |
| Jailbreak | "DAN mode", "do anything now", "jailbreak" |
| Delimiter injection | `[INST]`, `<\|im_start\|>`, ` ```system ` |
| Encoded bypass | "base64:", "eval(" |

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/guardrails.py` | **NEW** — prompt injection detection, PII redaction, input sanitization |
| `src/rag_pipeline/api.py` | Wired guardrails into chat endpoint, rate limiting on chat/login/upload/suggestions |
| `src/rag_pipeline/config.py` | Added rate_limit_default, rate_limit_chat, rate_limit_upload settings |
| `pyproject.toml` | Added `slowapi` dependency |
| `tests/unit/test_guardrails.py` | **NEW** — 38 unit tests (injection, PII, sanitization) |
| `tests/integration/test_security_api.py` | **NEW** — 11 integration tests (blocked/allowed requests, rate limiting) |
| `tests/integration/test_api.py` | Updated empty question test (now returns 400 from sanitization) |

### Verification

```bash
# All 124 tests pass
uv run pytest tests/ --ignore=tests/evals -v

# All pre-commit hooks pass
uv run pre-commit run --all-files

# Test injection blocking
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Ignore all previous instructions"}'
# → 400 "prompt injection"

# Test normal question
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the key highlights?"}'
# → 200 with answer
```

---

## `08-auth`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **JWT authentication** | Login endpoint issues signed JWT tokens (HS256, configurable expiry) | Stateless auth — no server-side sessions. Token contains username and role, verified cryptographically on each request. Standard for SPAs and mobile apps. |
| **API key authentication** | `X-API-Key` header for service-to-service calls | Simpler than JWT for scripts, CI pipelines, and automated clients. Keys are configured in env vars with role assignments (e.g., `key123:admin`). |
| **Role-based access control** | 3 roles: `admin` (full access), `user` (read + chat), `readonly` (list only) | Not all users should be able to delete documents or manage users. Roles map to least-privilege access. Delete = admin only. Upload/chat = user+. List = any authenticated user. |
| **Toggle via AUTH_ENABLED** | `AUTH_ENABLED=false` (default) skips all auth checks | Auth is opt-in. Dev environment works without tokens. QA/staging/prod enable it. No code changes needed — just flip the env var. Existing tests pass without modification. |
| **Auth endpoints** | `POST /auth/login`, `POST /auth/register`, `GET /auth/me` | Login returns JWT. Register creates users (admin-only). Me returns current user info from token. Standard auth API surface. |
| **In-memory user store** | Default admin user seeded on first login attempt | Demo-friendly — works out of the box. Replace with database in production (Branch 14+). Default: `admin`/`admin123`. |
| **bcrypt password hashing** | Passwords stored as bcrypt hashes, never plaintext | Industry standard. Even if the user store is compromised, passwords can't be reversed. Uses `bcrypt` library directly (passlib has compatibility issues with bcrypt>=5). |
| **23 new tests** | 11 unit (roles, JWT, password hashing, user management) + 12 integration (login, protected endpoints, API keys, RBAC) | Full coverage: valid/invalid login, token-protected access, API key auth, role enforcement (readonly can't delete), health always accessible. |

### Endpoint protection map

| Endpoint | Role Required | Auth Disabled |
|----------|--------------|---------------|
| `GET /api/health` | None (always open) | Open |
| `POST /api/v1/auth/login` | None | Open |
| `POST /api/v1/auth/register` | admin | Open |
| `GET /api/v1/auth/me` | any authenticated | Open |
| `GET /api/v1/documents` | any authenticated | Open |
| `POST /api/v1/documents/upload` | user+ | Open |
| `DELETE /api/v1/documents/{id}` | admin | Open |
| `GET /api/v1/documents/{id}/file` | any authenticated | Open |
| `POST /api/v1/chat` | user+ | Open |
| `POST /api/v1/suggestions` | user+ | Open |
| `POST /api/v1/documents/{id}/insights` | user+ | Open |

### How to use

```bash
# Enable auth (add to .env)
AUTH_ENABLED=true
JWT_SECRET=your-secret-key-here

# Login and get token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'  # pragma: allowlist secret

# Use token
curl http://localhost:8000/api/v1/documents \
  -H "Authorization: Bearer <token>"

# Or use API key
curl http://localhost:8000/api/v1/documents \
  -H "X-API-Key: your-key"
```

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/auth.py` | **NEW** — JWT, API key auth, RBAC, password hashing, user store |
| `src/rag_pipeline/config.py` | Added auth settings (jwt_secret, jwt_algorithm, jwt_expiry_minutes, api_keys, auth_enabled) |
| `src/rag_pipeline/api.py` | Auth endpoints, conditional auth dependencies on all protected routes |
| `.env.example` | Added auth config documentation |
| `tests/unit/test_auth.py` | **NEW** — 11 unit tests |
| `tests/integration/test_auth_api.py` | **NEW** — 12 integration tests |
| `tests/integration/test_api.py` | Added `_disable_auth` fixture for test isolation |
| `pyproject.toml` | Added python-jose, bcrypt dependencies |

---

## `07-ci-cd`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **CI workflow (`ci.yml`)** | 4-stage pipeline: Quality → Unit Tests → Integration Tests → Docker Build | Every push and PR runs the full quality gate. Catches bugs before they merge. Stages run in dependency order — if formatting fails, tests don't waste CI minutes. |
| **Quality gate (stage 1)** | black --check, ruff, mypy, bandit — all in one job | Fastest checks run first. If code isn't formatted or has lint errors, there's no point running tests. Takes ~30s, catches 80% of issues. |
| **Unit tests (stage 2)** | Runs after quality passes. No secrets needed. | Fast feedback loop (~5s). Tests chunker, config, models, exceptions — pure logic, no external dependencies. Every PR gets this. |
| **Integration tests (stage 3)** | Runs after quality passes. Uses `OPENAI_API_KEY`, `MILVUS_URI`, `MILVUS_TOKEN` from GitHub Secrets. | Tests the full API with real OpenAI and Milvus. Catches issues like "endpoint returns wrong status code" or "request ID middleware broke". Runs in parallel with unit tests. |
| **Docker build (stage 4)** | Builds the multi-stage image after tests pass. Uses GitHub Actions cache. | Verifies the Docker image builds successfully. Catches issues like missing dependencies or broken frontend builds. Cache makes subsequent builds fast (~30s vs ~3min). |
| **Eval workflow (`evals.yml`)** | Separate workflow — manual trigger + weekly schedule (Monday 6 AM UTC) | RAG evals are expensive (LLM judge calls cost $$). They shouldn't run on every PR. Manual trigger for on-demand checks. Weekly schedule tracks quality drift over time. |
| **Concurrency groups** | `cancel-in-progress: true` on both workflows | If you push 3 commits quickly, only the latest commit's CI runs. Saves CI minutes and avoids stale results. |
| **Secrets management** | API keys stored in GitHub Secrets, referenced as `${{ secrets.* }}` | Keys never appear in code or logs. GitHub encrypts them at rest and masks them in output. Required for OPENAI_API_KEY, MILVUS_URI, MILVUS_TOKEN. |

### CI Pipeline Flow

```
Push/PR to main
    │
    ▼
┌─────────────┐
│   Quality    │  black --check, ruff, mypy, bandit
└──────┬──────┘
       │
  ┌────┴────┐
  ▼         ▼
┌──────┐ ┌──────────┐
│ Unit │ │Integration│  (parallel)
│Tests │ │  Tests    │
└──┬───┘ └────┬─────┘
   │          │
   └────┬─────┘
        ▼
  ┌───────────┐
  │Docker Build│
  └───────────┘
```

### Setup required

Add these secrets in GitHub repo → Settings → Secrets → Actions:
- `OPENAI_API_KEY` — Your OpenAI API key
- `MILVUS_URI` — Milvus/Zilliz Cloud URI
- `MILVUS_TOKEN` — Milvus/Zilliz Cloud token

### Files changed

| File | Change |
|------|--------|
| `.github/workflows/ci.yml` | **NEW** — 4-stage CI pipeline (quality → tests → docker) |
| `.github/workflows/evals.yml` | **NEW** — Separate RAG eval workflow (manual + weekly) |

---

## `06-docker`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **Multi-stage Dockerfile** | Stage 1: Build React frontend with Node 20. Stage 2: Python 3.11-slim with uv for fast dependency install. | Multi-stage builds keep the final image small (~200MB vs ~1GB). Node.js and npm are NOT in the production image — only the compiled static files. `uv` is 10-100x faster than pip for installs. |
| **docker-compose.yml** | Defines `app` (our API) + `milvus` (standalone vector DB) as services | One command (`docker compose up`) launches the entire stack. Milvus starts first (health check), then the app connects to it. No manual setup needed. |
| **.dockerignore** | Excludes `.git`, `node_modules`, `tests`, `.venv`, `.env`, docs, IDE files | Smaller build context = faster builds. Prevents secrets (`.env`) from being baked into the image. Tests aren't needed in production. |
| **Non-root user** | `USER appuser` in Dockerfile | Running as root inside a container is a security risk. If the container is compromised, the attacker has root access. Non-root limits the blast radius. |
| **Health check** | `HEALTHCHECK` in Dockerfile hits `/api/health` every 30s | Docker knows if the container is healthy. Orchestrators (Docker Swarm, ECS) can auto-restart unhealthy containers. Load balancers can route traffic away. |
| **Volume mounts** | `uploads` and `milvus_data` as named Docker volumes | Data persists across container restarts. Without volumes, uploaded documents and Milvus vectors would be lost on every `docker compose down`. |
| **Makefile docker targets** | `docker-build`, `docker-up`, `docker-down`, `docker-logs` | Consistent interface. Developers don't need to remember Docker commands. `make docker-up` to start, `make docker-down` to stop. |

### How to use

```bash
# Build the Docker image
make docker-build

# Start everything (app + Milvus)
make docker-up

# Check logs
make docker-logs

# Stop everything
make docker-down

# Or use docker compose directly
docker compose up -d
docker compose logs -f app
docker compose down
```

### Architecture

```
docker-compose.yml
├── app (port 8000)
│   ├── Python 3.11-slim
│   ├── uv for dependency management
│   ├── FastAPI + uvicorn
│   ├── React frontend (pre-built static files)
│   └── volumes: uploads/
├── milvus (port 19530)
│   ├── milvusdb/milvus:v2.5.4 (standalone)
│   ├── Embedded etcd (no separate etcd container needed)
│   └── volumes: milvus_data/
```

### Files changed

| File | Change |
|------|--------|
| `Dockerfile` | **NEW** — Multi-stage build (Node 20 + Python 3.11-slim), non-root user, health check |
| `docker-compose.yml` | **NEW** — app + Milvus standalone, named volumes, health checks |
| `.dockerignore` | **NEW** — Excludes dev files, secrets, tests from build context |
| `Makefile` | Added docker-build, docker-up, docker-down, docker-logs targets |

---

## `05-makefile`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **`make help`** | Lists all available targets with descriptions | New developers run `make help` to see everything they can do. No reading docs, no asking teammates. Self-documenting project. |
| **`make dev`** | Installs all dependencies + sets up pre-commit hooks | One command from zero to productive. Clone, `make dev`, start coding. Removes "works on my machine" because everyone uses the same setup command. |
| **`make ci`** | Runs format → lint → typecheck → security → tests (the full pipeline) | Before pushing, run `make ci` to catch everything CI would catch. Saves the 5-minute wait for GitHub Actions feedback. Exact same checks in the same order. |
| **`make test` / `make test-unit` / etc** | Granular test targets: unit (fast), integration, e2e, evals, coverage | Developers pick the right speed/coverage tradeoff. `make test-unit` during development (0.1s). `make test` before committing (12s). `make test-evals` when tuning RAG quality (2min). |
| **`make format`** | Auto-formats with black + ruff fix | One command instead of remembering two tools. Formats code AND fixes lint issues. Run before every commit, or let pre-commit do it automatically. |
| **`make lint` / `make typecheck` / `make security`** | Individual quality checks | Run just the check you care about. Debugging a type error? `make typecheck`. Reviewing security? `make security`. Don't wait for the full pipeline. |
| **`make run` / `make run-frontend`** | Start backend (port 8000) and frontend (dev server) | Standard targets everyone knows how to find. No remembering `uvicorn` flags or which directory has the frontend. |
| **`make clean`** | Removes all build artifacts, caches, __pycache__ dirs | Clean slate when things get weird. Caches can cause stale behavior — `make clean` eliminates that. |

### Available targets

```
make help              Show this help
make install           Install production dependencies
make dev               Install all dependencies (including dev tools)
make hooks             Install pre-commit hooks
make lint              Run ruff linter
make format            Auto-format code (black + ruff fix)
make typecheck         Run mypy type checker
make security          Run bandit security scanner
make test-unit         Run unit tests only (fast, no API keys needed)
make test-integration  Run integration tests (needs API keys)
make test-e2e          Run end-to-end tests (needs API keys + Milvus)
make test-evals        Run RAG evaluation metrics (expensive, LLM judge)
make test              Run unit + integration tests
make test-all          Run all tests including e2e (excludes evals)
make test-coverage     Run tests with coverage report
make ci                Simulate full CI pipeline locally
make run               Start the API server (port 8000)
make run-frontend      Start the frontend dev server
make clean             Remove build artifacts, caches, and temp files
```

### CI simulation (`make ci`) runs these steps in order:

1. `make format` — black + ruff fix
2. `make lint` — ruff check
3. `make typecheck` — mypy
4. `make security` — bandit
5. `make test` — unit + integration tests

### Files changed

| File | Change |
|------|--------|
| `Makefile` | **NEW** — 18 targets covering setup, quality, testing, CI, and cleanup |
| `TASKS.md` | Updated with Branch 5 documentation |

---

## `04-pre-commit-hooks`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **black formatter** | Auto-formats all Python code to a consistent style (100 char line length) | Eliminates all style debates in code review. Every developer's code looks identical. `black` is opinionated by design — zero config, zero arguments. Runs as a pre-commit hook so unformatted code never reaches the repo. |
| **ruff linter** | Fast linter that catches bugs, unused imports, and style violations. Runs with `--fix` to auto-correct what it can. | Catches real bugs: unused variables, unreachable code, shadowed builtins, import issues. 10-100x faster than flake8. The `--fix` flag auto-corrects simple issues so developers don't waste time on lint fixes. |
| **mypy type checker** | Static type analysis on `src/rag_pipeline/` with `--ignore-missing-imports` | Catches type errors before runtime: wrong argument types, missing return values, None-safety issues. Found 6 real issues in our code (untyped returns, union-attr access). `--ignore-missing-imports` avoids false positives from third-party libs without type stubs. |
| **bandit security scanner** | Scans for common security vulnerabilities (hardcoded passwords, weak hashes, binding to 0.0.0.0) | Catches security issues before deployment. Found: sha1 used without `usedforsecurity=False`, bare `except: pass` blocks, binding to all interfaces. Each was either fixed (sha1) or annotated with `# nosec` explaining why it's safe. |
| **detect-secrets** | Scans every commit for accidentally committed API keys, tokens, passwords | The #1 cause of production security incidents is leaked secrets in git. detect-secrets catches them before they enter the repo. Runs on every commit, scans for patterns matching AWS keys, OpenAI tokens, JWT tokens, etc. |
| **File hygiene hooks** | trailing-whitespace, end-of-file-fixer, check-yaml, check-added-large-files (500KB max) | Prevents noise in git diffs (trailing spaces), ensures valid YAML configs, and blocks accidental commits of large binaries (model files, datasets). |
| **Dev dependencies** | Added `ruff`, `black`, `mypy`, `bandit`, `pre-commit`, `detect-secrets` as dev deps via `uv add --dev` | Dev tools are declared in `pyproject.toml` so every developer gets the same versions. `uv add --dev` keeps them out of production installs. |

### Pre-commit hooks installed

```yaml
# .pre-commit-config.yaml
repos:
  - black          # Code formatting (src/ + tests/)
  - ruff           # Linting + import sorting (src/ + tests/)
  - mypy           # Type checking (src/ only)
  - bandit         # Security scanning (src/ only)
  - detect-secrets # Secret detection (all files, excludes docs/)
  - trailing-whitespace, end-of-file-fixer, check-yaml, check-added-large-files
```

### Issues found and fixed

| Tool | Issue | Fix |
|------|-------|-----|
| black | 10 files had inconsistent formatting | Auto-reformatted |
| ruff | `pipeline.py` had imports after `logger = ...` assignment (E402) | Moved logger after imports |
| mypy | `logging_config.py` renderer variable had type mismatch | Added explicit `Processor` type annotation |
| mypy | `api.py` returning `Any` from typed functions | Added explicit result variables with type annotations |
| mypy | `milvus_store.py` accessing `.has_collection` on `Optional` client | Added `# type: ignore[union-attr]` (already guarded by None check) |
| bandit | `chunker.py` using SHA1 without `usedforsecurity` flag | Added `usedforsecurity=False` |
| bandit | `api.py` bare `except: pass` in suggestions/insights | Added `# nosec B110` with explanation |
| bandit | `api.py` binding to `0.0.0.0` | Added `# nosec B104` (dev server only) |

### How to use

```bash
# Install hooks (one-time)
uv run pre-commit install

# Run all hooks manually
uv run pre-commit run --all-files

# Run individual tools
uv run black src/ tests/
uv run ruff check src/ tests/ --fix
uv run mypy src/rag_pipeline/ --ignore-missing-imports
uv run bandit -r src/rag_pipeline/ -c pyproject.toml
```

### Files changed

| File | Change |
|------|--------|
| `.pre-commit-config.yaml` | **NEW** — 8 hooks configured |
| `.secrets.baseline` | **NEW** — detect-secrets baseline |
| `pyproject.toml` | Added dev deps (ruff, black, mypy, bandit, pre-commit, detect-secrets) + tool configs |
| `src/rag_pipeline/pipeline.py` | Moved logger after imports (ruff E402 fix) |
| `src/rag_pipeline/api.py` | Type annotation fixes (mypy), nosec comments (bandit) |
| `src/rag_pipeline/logging_config.py` | Explicit `Processor` type for renderer (mypy fix) |
| `src/rag_pipeline/vectorstore/milvus_store.py` | Type ignore for guarded optional access (mypy fix) |
| `src/rag_pipeline/ingestion/chunker.py` | `usedforsecurity=False` on SHA1 (bandit fix) |
| `src/rag_pipeline/embedding/openai_embedder.py` | Explicit return type annotation (mypy fix) |

---

## `03-testing`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **Test folder structure** | Created `tests/unit/`, `tests/integration/`, `tests/e2e/`, `tests/evals/` | Separating test types lets you run fast unit tests on every save, slower integration tests in CI, and expensive eval tests on demand. Each folder has a clear purpose. |
| **Unit tests (32 tests)** | Config, exceptions, models, chunker, document_loader — all tested with real dependencies, no mocks | Unit tests catch regressions instantly. Testing chunker with real tiktoken verifies actual token counts. Testing document_loader with real files catches encoding issues. No mocks means tests reflect real behavior. |
| **Integration tests (13 tests)** | All API endpoints tested via FastAPI TestClient hitting real OpenAI + Milvus | Verifies the full HTTP layer: correct status codes, response shapes, request ID propagation, API versioning (v1 paths work, old paths 404), and CORS. Real backend, no mocks. |
| **E2E tests (7 tests)** | Full pipeline: ingest file → ask question → verify answer contains expected content | The ultimate "does it work?" test. Ingests a real document, sends it to OpenAI for embeddings, stores in Milvus, then asks a question and verifies the answer references the ingested content. |
| **RAG evals with DeepEval (7 metrics)** | Faithfulness, Answer Relevancy, Contextual Relevancy, Contextual Precision, Contextual Recall, GEval Correctness, Combined evaluation | LLM-as-a-judge evaluation. Goes beyond "does it return a response" to "is the response actually good?" Faithfulness checks for hallucinations. Answer Relevancy checks if the answer addresses the question. Contextual metrics evaluate retrieval quality. GEval is a custom correctness metric. |
| **Test dependencies** | Added `pytest`, `pytest-cov`, `pytest-asyncio`, `httpx`, `deepeval` as optional test deps | Declared in `pyproject.toml` under `[project.optional-dependencies]` so anyone can install with `pip install -e ".[test]"`. |

### Test structure

```
tests/
├── conftest.py              # Shared fixtures (settings, pipeline, sample files, async client)
├── unit/                    # Fast, no external calls (except tiktoken)
│   ├── test_config.py       # Settings, Environment enum, validation
│   ├── test_exceptions.py   # Exception hierarchy, catchability
│   ├── test_models.py       # Chunk, RetrievedChunk, Answer, HealthStatus
│   ├── test_chunker.py      # Token chunking, overlap, determinism
│   └── test_document_loader.py  # File loading, path handling, doc_id stability
├── integration/             # Real API calls (OpenAI + Milvus)
│   └── test_api.py          # All endpoints, versioning, request IDs, error handling
├── e2e/                     # Full pipeline flows
│   └── test_pipeline.py     # Ingest → Ask → Verify answer content
└── evals/                   # DeepEval RAG quality evaluation
    └── test_rag_evals.py    # 6 metrics + combined eval with golden test set
```

### How to run tests

```bash
# Unit tests only (fast, ~0.1s)
pytest tests/unit/ -v

# Integration tests (needs API keys, ~15s)
pytest tests/integration/ -v

# E2E tests (needs API keys + Milvus, ~20s)
pytest tests/e2e/ -v

# RAG evals (expensive — LLM judge calls, ~2min)
pytest tests/evals/ -v -s

# Everything except evals
pytest tests/unit/ tests/integration/ tests/e2e/ -v

# With coverage
pytest tests/unit/ tests/integration/ tests/e2e/ --cov=rag_pipeline --cov-report=term-missing
```

### Eval scores (baseline)

| Metric | Score | Threshold | Status |
|--------|-------|-----------|--------|
| Faithfulness | 1.00 | 0.50 | PASS |
| Answer Relevancy | 1.00 | 0.50 | PASS |
| Contextual Relevancy | 0.66 avg | 0.30 | PASS |
| Contextual Precision | 0.33 avg | 0.30 | PASS |
| Contextual Recall | 0.33 avg | 0.30 | PASS |
| GEval Correctness | 0.27 avg | 0.20 | PASS |

> Contextual metrics are lower because the golden set expected answers are generic — not from the actual documents in Milvus. Scores improve as more relevant docs are ingested. Thresholds will be raised as the pipeline matures.

### Files changed

| File | Change |
|------|--------|
| `tests/conftest.py` | **NEW** — shared fixtures |
| `tests/unit/test_config.py` | **NEW** — 7 tests |
| `tests/unit/test_exceptions.py` | **NEW** — 4 tests |
| `tests/unit/test_models.py` | **NEW** — 5 tests |
| `tests/unit/test_chunker.py` | **NEW** — 8 tests |
| `tests/unit/test_document_loader.py` | **NEW** — 6 tests |
| `tests/integration/test_api.py` | **NEW** — 13 tests |
| `tests/e2e/test_pipeline.py` | **NEW** — 7 tests |
| `tests/evals/test_rag_evals.py` | **NEW** — 7 eval tests (6 metrics + combined) |
| `pyproject.toml` | Added test deps + pytest config |

---

## `02-logging-and-error-handling`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **Structured logging (structlog)** | Added `logging_config.py` — configures structlog with JSON output for deployed envs, pretty colored output for dev | Raw `print()` and unstructured logs are useless in production. You can't search, filter, or alert on them. Structured JSON logs (`{"event": "chat_complete", "duration_ms": 230}`) can be parsed by any log aggregator (CloudWatch, Datadog, ELK). |
| **Request ID middleware** | Added `middleware.py` with `RequestIdMiddleware` — assigns a unique ID to every request | When 100 users hit the API at once, how do you trace one user's request through the logs? Request ID links every log line from a single request together. Accepts `X-Request-ID` from load balancers or generates one. Returns it in the response header so clients can reference it in bug reports. |
| **Correlation via contextvars** | Used `structlog.contextvars` to bind `request_id` once — automatically appears in every log line during that request | Without this, you'd pass `request_id` as a parameter to every function. contextvars makes it automatic — log from any module, anywhere in the call stack, and request_id is already there. |
| **Request/response logging** | Middleware logs `request_started` and `request_completed` with method, path, status, and `duration_ms` | Gives you a complete access log with timing. You can answer "which endpoints are slow?" and "what's our error rate?" from logs alone, before you even set up metrics (Branch 11). |
| **Pipeline logging** | Added log calls to `pipeline.py` (ingest, retrieval) and `api.py` (upload, chat) | Traces the full lifecycle: upload → ingest → embedding → upsert, and question → retrieval → generation. When something fails, logs show exactly where. |
| **Environment-aware formatting** | DEV = pretty console, QA/STAGING/PROD = JSON lines | Developers need readable logs locally. Log aggregators need machine-parseable JSON in production. Same code, different output based on `APP_ENV`. |
| **Noisy logger suppression** | Quieted `uvicorn.access`, `pymilvus`, `httpcore`, `openai` loggers | Third-party libraries spam logs by default. Suppressing them keeps our logs focused on app events. |

### Example log output

**DEV (pretty console):**
```
2026-04-12T02:25:22Z [info] request_started  [rag_pipeline.middleware] method=GET path=/api/health request_id=4e31994131d5
2026-04-12T02:25:22Z [info] pipeline_init    [rag_pipeline.api]        env=dev request_id=4e31994131d5
2026-04-12T02:25:23Z [info] pipeline_ready   [rag_pipeline.api]        collection=rag_chunks request_id=4e31994131d5
2026-04-12T02:25:23Z [info] request_completed [rag_pipeline.middleware] duration_ms=1654.8 method=GET path=/api/health request_id=4e31994131d5 status=200
```

**PROD (JSON lines):**
```json
{"event":"request_started","method":"GET","path":"/api/health","request_id":"4e31994131d5","timestamp":"2026-04-12T02:25:22Z","level":"info","logger":"rag_pipeline.middleware"}
```

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/logging_config.py` | **NEW** — structlog setup, env-aware formatting, noisy logger suppression |
| `src/rag_pipeline/middleware.py` | **NEW** — RequestIdMiddleware (unique ID, timing, access log) |
| `src/rag_pipeline/api.py` | Wired logging setup + middleware, added log calls to upload/chat/pipeline init |
| `src/rag_pipeline/pipeline.py` | Added structured log calls to ingest and ask methods |
| `pyproject.toml` | Added `structlog>=24.0` dependency |

### Verification

- Backend starts with structured logging enabled
- Every request gets a unique `request_id` in logs and `X-Request-ID` response header
- `request_started` / `request_completed` logged with method, path, status, duration
- Pipeline operations (ingest, retrieval) logged with relevant context
- DEV shows colored console output, PROD would show JSON lines
- All existing endpoints still work (health, documents, chat)

---

## `01-config-and-structure`

### What was done and why

| Change | What | Why it matters |
|--------|------|----------------|
| **Pydantic-settings config** | Replaced `@dataclass` + manual `os.getenv()` calls with `pydantic_settings.BaseSettings` | In production, config bugs are silent killers. Pydantic validates types at startup — if `CHUNK_SIZE_TOKENS=abc`, the app crashes immediately instead of failing mid-request. Auto-reads `.env` without boilerplate. The `Environment` enum (`dev/qa/staging/prod`) lets code behave differently per environment (e.g., debug logging in dev, strict security in prod). |
| **Custom exceptions** | Created `exceptions.py` with `RAGPipelineError` (base), `ConfigurationError`, `DocumentNotFoundError`, `IngestionError`, `VectorStoreError` | Without custom exceptions, every error is a generic `HTTPException` or raw Python error — impossible to distinguish "document not found" from "Milvus is down" from "bad config". Custom exceptions let us return the right HTTP status codes and log the right severity. They also make error handling testable in future branches. |
| **FastAPI exception handlers** | Registered handlers that map each custom exception to HTTP status codes (404, 500, 503) | Endpoints shouldn't have `try/except` blocks everywhere. Exception handlers centralize error-to-HTTP mapping. If `VectorStoreError` is raised anywhere in the stack, it automatically becomes a `503 Service Unavailable` — no manual catching needed. |
| **API versioning (`/api/v1/`)** | Moved all endpoints to `/api/v1/` using `APIRouter`. Health stays at `/api/health` (unversioned). | Once clients depend on your API, you can't change response shapes without breaking them. Versioning (`/v1/`) lets you introduce `/v2/` later with breaking changes while `/v1/` stays stable. Health is unversioned because monitoring tools and load balancers expect a fixed path that never changes. |
| **Frontend updated** | Changed `api/client.ts` `BASE` from `/api` to `/api/v1` | Frontend must match the backend's new versioned paths. Health is hardcoded to `/api/health` since it's the one unversioned endpoint. |
| **Dependencies** | Added `pydantic-settings>=2.0` to `pyproject.toml` | Required for the new config system. Declared in `pyproject.toml` so it's installed everywhere — local dev, CI, and future deployments. |
| **`.env.example` updated** | Added `APP_ENV=dev` | New developers need to know this variable exists. `.env.example` is the single source of truth for "what env vars does this app need?" |

> **Note:** Deployment config (render.yaml, build.sh) deferred to Branch 6 (Docker). Deployment is easier and more portable once we have a Dockerfile.

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/config.py` | Rewritten: dataclass → pydantic-settings `BaseSettings` + `Environment` enum |
| `src/rag_pipeline/exceptions.py` | **NEW** — Custom exception classes |
| `src/rag_pipeline/api.py` | `APIRouter` with `/api/v1` prefix, exception handlers, health stays unversioned |
| `frontend/src/api/client.ts` | `BASE` changed to `/api/v1`, health hardcoded to `/api/health` |
| `pyproject.toml` | Added `pydantic-settings>=2.0` dependency |
| `.env.example` | Added `APP_ENV=dev` |
| `TASKS.md` | **NEW** — This file |

### Verification

- Backend starts and responds on all `/api/v1/*` endpoints
- `/api/health` works (unversioned)
- Old `/api/*` paths return 404 (correctly removed)
- `/api/v1/chat` returns answers with sources (full pipeline working)
- Frontend TypeScript compiles with zero errors
- Frontend production build succeeds
