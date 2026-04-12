# Branch 11: Observability

**Environment:** STAGING
**Previous Branch:** `10-load-testing`
**Next Branch:** `12-monitoring`

---

## What Changed From Branch 10

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/metrics.py` | **NEW** — Prometheus counters, histograms, gauges for all pipeline stages |
| `src/rag_pipeline/api.py` | Added `/metrics` endpoint (Prometheus scrape target) |
| `src/rag_pipeline/middleware.py` | Added request latency histogram, request counter |
| `src/rag_pipeline/embedding/openai_embedder.py` | Added embedding latency + token count metrics |
| `src/rag_pipeline/generation/generator.py` | Added generation latency + token usage metrics |
| `src/rag_pipeline/pipeline.py` | Added ingestion + retrieval metrics |
| `tests/unit/test_metrics.py` | **NEW** — Metrics registration and recording tests |
| `tests/integration/test_metrics_api.py` | **NEW** — `/metrics` endpoint tests |
| `pyproject.toml` | Added `prometheus-client` dependency |

---

## Commands to Run

```bash
# 1. Switch to this branch
git checkout 11-observability
uv sync

# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 2. Start the server
uv run uvicorn rag_pipeline.api:app --port 8000 --reload

# 3. Make a few requests
curl http://localhost:8000/api/health
curl http://localhost:8000/api/v1/documents

# 4. View Prometheus metrics
curl http://localhost:8000/metrics
```

### Start the frontend (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Show the metrics output

```bash
curl -s http://localhost:8000/metrics | head -30
```

Expected output:
```
# HELP http_requests_total Total HTTP requests
# TYPE http_requests_total counter
http_requests_total{method="GET",endpoint="/api/health",status="200"} 2.0

# HELP http_request_duration_seconds HTTP request latency
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{le="0.01",...} 1.0

# HELP llm_generation_duration_seconds LLM generation time
# HELP llm_tokens_used_total Tokens used by LLM
# HELP llm_cost_usd_total Estimated LLM cost in USD
```

### Show the metrics module

```bash
cat src/rag_pipeline/metrics.py
```

Key metrics to point out:

```python
# Request metrics
REQUEST_COUNT    = Counter("http_requests_total", "Total requests", ["method", "endpoint", "status"])
REQUEST_LATENCY  = Histogram("http_request_duration_seconds", "Request latency")

# LLM metrics (unique to AI apps)
LLM_LATENCY     = Histogram("llm_generation_duration_seconds", "LLM call time")
LLM_TOKENS      = Counter("llm_tokens_used_total", "Tokens consumed", ["type"])  # prompt/completion
LLM_COST        = Counter("llm_cost_usd_total", "Estimated LLM cost in USD")

# Pipeline metrics
INGESTION_COUNT  = Counter("documents_ingested_total", "Documents ingested")
RETRIEVAL_LATENCY = Histogram("retrieval_duration_seconds", "Vector search time")
```

> "Regular apps track requests and latency. LLM apps also need to track token usage, cost, and model performance. That LLM_COST counter tells you exactly how much money your app is spending."

### Run the tests

```bash
uv run pytest tests/unit/test_metrics.py -v
uv run pytest tests/integration/test_metrics_api.py -v
```

### Cleanup (before switching branches)

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Three Pillars of Observability

| Pillar | Tool | Branch |
|--------|------|--------|
| **Metrics** | Prometheus (this branch) | 11 |
| **Traces** | LangSmith (next branch) | 12 |
| **Logs** | structlog (Branch 02) | 02 |

> "Logs tell you WHAT happened. Metrics tell you HOW MUCH. Traces tell you WHERE the time went. You need all three."

---

## Teaching Summary

> "Metrics are your dashboard numbers. How many requests per second? What's the p99 latency? How much are we spending on LLM calls? Prometheus collects these, and any monitoring tool (Grafana, Datadog, CloudWatch) can scrape the `/metrics` endpoint."

**Next:** `git checkout 12-monitoring` — LangSmith tracing for LLM observability.
