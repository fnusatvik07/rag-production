# Branch 10: Load Testing

**Environment:** QA
**Previous Branch:** `09-security-and-guardrails`
**Next Branch:** `11-observability`

---

## What Changed From Branch 09

| File | What Changed |
|------|-------------|
| `tests/load/locustfile.py` | New - Locust load test scenarios (health, read, chat, authenticated) |
| `tests/load/k6_load_test.js` | New - k6 load test with SLA thresholds (smoke, load, stress) |
| `Makefile` | Added `load-test`, `load-test-k6` targets |
| `pyproject.toml` | Added locust dependency |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 10-load-testing
uv sync

lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

uv run uvicorn rag_pipeline.api:app --port 8000 --reload &
```

---

## Try It

### 1. Run Locust with the web UI

```bash
uv run locust -f tests/load/locustfile.py --host http://localhost:8000
```

Open http://localhost:8089 in a browser. Set users to 10 and spawn rate to 2, then click Start. You will see live charts for requests per second, response times, and failure rates. The locustfile defines four user types - HealthCheckUser (baseline latency), ReaderUser (document listing), ChatUser (LLM-bound questions), and AuthenticatedUser (full login-to-chat workflow).

### 2. Run Locust headless for CI-style output

```bash
uv run locust -f tests/load/locustfile.py \
  --host http://localhost:8000 \
  --headless -u 10 -r 2 -t 30s
```

This runs 10 virtual users for 30 seconds and prints a summary table with min/max/median/p95 latencies and failure counts for each endpoint. No browser needed.

### 3. Run k6 load tests with SLA thresholds

```bash
brew install k6
k6 run tests/load/k6_load_test.js
```

k6 runs three scenarios back-to-back - smoke (1 user, 30s), load (ramp to 10 users), and stress (ramp to 30 users). It checks built-in thresholds: health endpoint p95 under 500ms, chat p95 under 30s, chat error rate under 10%, overall HTTP failure rate under 15%. If any threshold fails, the exit code is non-zero - useful for CI gates.

### 4. Compare Locust vs k6 results

After running both, compare:
- Locust gives you an interactive dashboard and is written in Python - good for exploring performance interactively
- k6 gives you hard pass/fail SLA thresholds and is designed for CI pipelines - good for automated performance gates

### 5. Use the Makefile targets

```bash
make load-test        # Runs Locust headless
make load-test-k6     # Runs k6
```

---

## Frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
lsof -ti:8089 | xargs kill -9 2>/dev/null; echo "Locust stopped"
```

---

## Summary

This branch adds two load testing tools - Locust for interactive Python-based testing with a web dashboard, and k6 for CI-friendly JavaScript tests with built-in SLA thresholds. Running load tests before deploying reveals performance bottlenecks and latency budgets, especially for the LLM-bound chat endpoint.

**Next:** `git checkout 11-observability` - Prometheus metrics, LLM cost tracking, request/response metrics.
