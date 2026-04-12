# Branch 11: Observability

**Environment:** STAGING
**Previous Branch:** `10-load-testing`
**Next Branch:** `12-monitoring`

---

## What Changed From Branch 10

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/metrics.py` | New - Prometheus counters, histograms, gauges for HTTP, LLM, and pipeline stages |
| `src/rag_pipeline/api.py` | Added `/metrics` endpoint (Prometheus scrape target) |
| `src/rag_pipeline/middleware.py` | Added request latency histogram and request counter middleware |
| `src/rag_pipeline/embedding/openai_embedder.py` | Added embedding latency and token count metrics |
| `src/rag_pipeline/generation/generator.py` | Added generation latency and token usage metrics |
| `src/rag_pipeline/pipeline.py` | Added ingestion and retrieval metrics |
| `tests/unit/test_metrics.py` | New - metrics registration and recording tests |
| `tests/integration/test_metrics_api.py` | New - `/metrics` endpoint tests |
| `pyproject.toml` | Added `prometheus-client` dependency |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 11-observability
uv sync

lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

---

## Try It

### 1. Check the metrics endpoint before any traffic

```bash
curl -s http://localhost:8000/metrics | head -20
```

You see metric definitions with zero values. The Prometheus exposition format lists each metric with `# HELP` and `# TYPE` headers.

### 2. Generate some traffic

```bash
curl -s http://localhost:8000/api/health > /dev/null
curl -s http://localhost:8000/api/health > /dev/null
curl -s http://localhost:8000/api/v1/documents > /dev/null
```

### 3. Check metrics again - see the counters change

```bash
curl -s http://localhost:8000/metrics | grep http_requests_total
```

You will see lines like `http_requests_total{method="GET",path="/api/health",status="200"} 2.0` - the counter incremented for each request you made.

### 4. Check request latency histograms

```bash
curl -s http://localhost:8000/metrics | grep http_request_duration
```

Histogram buckets show how many requests fell into each latency range (10ms, 50ms, 100ms, etc.). The `_sum` and `_count` values let you compute averages.

### 5. Make a chat request and observe LLM metrics

```bash
curl -s -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is this document about?"}'
```

Then check the LLM-specific metrics:

```bash
curl -s http://localhost:8000/metrics | grep llm_
```

You will see `llm_requests_total`, `llm_request_duration_seconds` (how long the LLM call took), `llm_tokens_total` (prompt and completion tokens), and `llm_cost_dollars_total` (estimated cost in USD).

### 6. Run the metrics tests

```bash
uv run pytest tests/unit/test_metrics.py -v
uv run pytest tests/integration/test_metrics_api.py -v
```

---

## Frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Send a few messages through the chat, then check `http://localhost:8000/metrics` again to see all the counters increment.

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Summary

This branch adds Prometheus metrics for HTTP requests (count, latency histograms), LLM calls (request count, latency, token usage, cost in USD), and RAG pipeline operations (ingestion, retrieval). The `/metrics` endpoint exposes all of this in Prometheus exposition format - any monitoring tool (Grafana, Datadog, CloudWatch) can scrape it to build dashboards and alerts.

**Next:** `git checkout 12-monitoring` - LangSmith tracing for full LLM observability.
