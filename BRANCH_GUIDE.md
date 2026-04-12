# DocuMind RAG - Production Ready

**Environment:** PROD
**Branch:** `main` - all features merged

---

## What Changed From Branch 15

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/streaming.py` | **NEW** - SSE streaming for real-time token delivery |
| `src/rag_pipeline/cache.py` | **NEW** - Semantic query cache (cosine similarity, LRU, TTL) |
| `src/rag_pipeline/queue.py` | **NEW** - Async ingestion queue (background thread, job tracking) |
| `src/rag_pipeline/api.py` | Added `/chat/stream`, `/cache/stats`, `/cache/clear`, `/ingestion/jobs` endpoints |
| `src/rag_pipeline/config.py` | Added `cache_enabled`, `cache_max_size`, `cache_ttl_seconds`, `async_ingestion` |
| `.github/workflows/deploy-prod.yml` | **NEW** - Production deploy with confirmation gate + CI check |
| `infra/terraform/deploy.sh` | **NEW** - Terraform + Docker + ECS deploy script |
| `tests/unit/test_streaming.py` | **NEW** - SSE format and token delivery tests |
| `tests/unit/test_cache.py` | **NEW** - 14 tests for semantic cache |
| `tests/unit/test_queue.py` | **NEW** - 9 tests for ingestion queue |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout main
uv sync

lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

---

## Try It

### 1. Start the server

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

### 2. Test SSE streaming

In another terminal:

```bash
curl -N http://localhost:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Explain what this document covers"}'
```

Tokens arrive one at a time as SSE events:

```
data: {"token": "The"}

data: {"token": " document"}

data: {"token": " covers"}

...

data: {"done": true, "model": "gpt-4o-mini", "provider": "openai"}
```

The `-N` flag disables curl buffering so you see each token as it arrives. This is the same pattern ChatGPT uses - the user sees the answer building in real time instead of waiting 3-5 seconds for the full response.

### 3. Test semantic caching

```bash
# First request - hits the LLM (takes ~2 seconds)
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is machine learning?"}'

# Same question again - instant response from cache
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is machine learning?"}'

# Similar question with different wording - also cached
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Explain machine learning to me"}'
```

The semantic cache compares query embeddings using cosine similarity. If the similarity exceeds 0.95 (configurable via `CACHE_SIMILARITY_THRESHOLD`), the cached answer is returned. "What is ML?" and "Explain ML" match because they mean the same thing, even though the words differ.

### 4. Check cache stats

```bash
curl http://localhost:8000/api/v1/cache/stats | python3 -m json.tool
```

Shows size, max size, total hits, similarity threshold, and TTL. Cache entries expire after `CACHE_TTL_SECONDS` (default 3600).

### 5. Clear the cache

```bash
curl -X POST http://localhost:8000/api/v1/cache/clear
```

### 6. Test async ingestion

```bash
# Upload a document - returns immediately with a job ID
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@uploads/sample.pdf"
```

The response is immediate: `{"job_id": "a1b2c3d4e5f6", "status": "queued"}`. Processing happens in a background thread.

```bash
# Check job status (replace with your job_id)
curl http://localhost:8000/api/v1/ingestion/jobs | python3 -m json.tool
```

Jobs progress from `queued` to `processing` to `completed` (or `failed`). Without the queue, the upload endpoint would block for 30+ seconds while it parses, chunks, and embeds the document.

### 7. Look at the production deploy workflow

```bash
cat .github/workflows/deploy-prod.yml
```

Production deploys require typing "deploy" to confirm. The workflow checks that CI passed on the commit and uses a GitHub environment with an approval gate. Multiple safeguards prevent accidental production deploys.

### 8. Run the full test suite

```bash
uv run pytest tests/unit/ tests/integration/ -v
```

237 tests across unit and integration suites cover every feature from Branch 01 through 16.

---

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 - the chat now uses SSE streaming, so tokens appear in real time. Repeated questions return instantly from the semantic cache. Document uploads return immediately with job tracking.

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Summary

This is the production-ready main branch with all 16 branches merged. It includes structured logging, 237 tests, pre-commit hooks, Docker, CI/CD, auth, security guardrails, load testing, Prometheus metrics, LangSmith tracing, secrets management, Terraform IaC, multi-provider LLM fallback with circuit breakers, SSE streaming, semantic caching, and async ingestion.

**To explore how each feature was built, start from `git checkout 00-prototype` and follow the BRANCH_GUIDE.md on each branch.**
