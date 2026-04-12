# Branch 02: Logging & Error Handling

**Environment:** DEV
**Previous Branch:** `01-config-and-structure`
**Next Branch:** `03-testing`

---

## What Changed From Branch 01

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/logging_config.py` | **NEW** — structlog setup: pretty in dev, JSON in prod |
| `src/rag_pipeline/middleware.py` | **NEW** — Request ID middleware (UUID per request, X-Request-ID header) |
| `src/rag_pipeline/api.py` | Added middleware registration, startup logging setup |
| `src/rag_pipeline/pipeline.py` | Added `logger` calls throughout ingest/ask/health |
| `pyproject.toml` | Added `structlog` dependency |

---

## Commands to Run

### Setup

```bash
# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

```bash
# 1. Switch to this branch
git checkout 02-logging-and-error-handling
uv sync

# 2. See what changed
git diff 01-config-and-structure..02-logging-and-error-handling --stat

# 3. Look at the logging config
cat src/rag_pipeline/logging_config.py
```

### Start the frontend (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Show the environment-aware logging

```bash
# DEV mode — pretty colored output (human-readable)
uv run uvicorn rag_pipeline.api:app --port 8000 --reload
# Then hit: curl http://localhost:8000/api/health
```

Students see colorized output like:
```
2024-04-12 10:30:15 [info] request_started  [rag_pipeline.middleware] method=GET path=/api/health request_id=a3f2b1c9d4e5
2024-04-12 10:30:15 [info] request_completed [rag_pipeline.middleware] method=GET path=/api/health status=200 duration_ms=12.3 request_id=a3f2b1c9d4e5
```

```bash
# PROD mode — JSON lines (machine-parseable for log aggregators)
APP_ENV=prod uv run uvicorn rag_pipeline.api:app --port 8000
# Then hit: curl http://localhost:8000/api/health
```

Students see JSON:
```json
{"event":"request_started","method":"GET","path":"/api/health","request_id":"a3f2b1c9d4e5","timestamp":"2024-04-12T10:30:15Z","level":"info","logger":"rag_pipeline.middleware"}
```

> "Same code, different output format based on environment. Dev gets readable logs, prod gets structured JSON that tools like Datadog, ELK, or CloudWatch can parse."

### Show the Request ID middleware

```bash
cat src/rag_pipeline/middleware.py
```

Key things to point out:

```python
class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # 1. Read existing ID from header (load balancer) or generate new one
        request_id = request.headers.get("x-request-id", uuid.uuid4().hex[:12])

        # 2. Bind to structlog — ALL logs in this request automatically get it
        structlog.contextvars.bind_contextvars(request_id=request_id)

        # 3. Time the request
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 1)

        # 4. Return request_id in response header for client-side correlation
        response.headers["X-Request-ID"] = request_id
```

```bash
# Verify the X-Request-ID header comes back
curl -v http://localhost:8000/api/health 2>&1 | grep -i x-request-id
# < X-Request-ID: a3f2b1c9d4e5

# Send a custom request ID (like a load balancer would)
curl -H "X-Request-ID: my-trace-123" http://localhost:8000/api/health
# Logs will show request_id=my-trace-123
```

### Show logging in the pipeline

```bash
grep -n "logger" src/rag_pipeline/pipeline.py
```

> "Now every ingest and query is logged with timing, chunk counts, and the request_id. When a user reports a slow query, grep for the request_id to see the full story."

### Cleanup (before switching branches)

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Why This Matters

### Before (Branch 00-01): Zero visibility

```bash
# User: "The app is slow"
# Team: "...no way to know what's happening"
```

### After (Branch 02): Full request tracing

```bash
# User: "The app is slow, the request ID is a3f2b1c9d4e5"
# Team: grep the logs for that ID, see every step with timing
grep "a3f2b1c9d4e5" /var/log/app.log
# request_started  path=/api/v1/chat  request_id=a3f2b1c9d4e5
# chunks_retrieved count=5 duration_ms=45 request_id=a3f2b1c9d4e5
# llm_call_complete tokens=320 duration_ms=1200 request_id=a3f2b1c9d4e5
# request_completed status=200 duration_ms=1260 request_id=a3f2b1c9d4e5
```

### structlog vs stdlib logging

| Feature | `logging` (stdlib) | `structlog` |
|---|---|---|
| Key-value context | Manual string formatting | Native: `logger.info("event", key=value)` |
| Request correlation | Thread-local hacks | `contextvars` — async-safe |
| JSON output | Requires custom formatter | Built-in `JSONRenderer` |
| Per-env formatting | Write it yourself | One-line toggle (dev vs prod) |

---

## What's Still Missing

- No tests yet (Branch 03) — "How to verify logging doesn't break the API?"
- No pre-commit hooks (Branch 04) — "What ensures code quality?"
- No Docker (Branch 06) — "Where do logs go in production?"

---

## Teaching Summary

> "If it's not logged, it didn't happen. Structured logging with request IDs enables tracing any request through every layer of the system. JSON output in prod means the log aggregator can search, filter, and alert on specific fields."

**Next:** `git checkout 03-testing` — Adds unit tests, integration tests, and RAG-specific evaluations.
