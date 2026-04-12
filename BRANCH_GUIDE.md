# Branch 02: Logging & Error Handling

**Previous Branch:** `01-config-and-structure`
**Next Branch:** `03-testing`

---

## What Changed From Branch 01

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/logging_config.py` | **NEW** - structlog setup: pretty console in dev, JSON lines in prod |
| `src/rag_pipeline/middleware.py` | **NEW** - Request ID middleware (UUID per request, X-Request-ID header, duration tracking) |
| `src/rag_pipeline/api.py` | Wired logging setup + middleware, added log calls to upload/chat/pipeline init |
| `src/rag_pipeline/pipeline.py` | Added structured log calls to ingest and ask methods |
| `pyproject.toml` | Added `structlog` dependency |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 02-logging-and-error-handling
uv sync

lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
```

---

## Try It

### 1. Start the server and observe structured dev logs

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

In a separate terminal, hit the health endpoint:

```bash
curl -s http://localhost:8000/api/health | python3 -m json.tool
```

Back in the server terminal, you should see colorized log lines like:

```
2026-04-12T10:30:15Z [info] request_started  [rag_pipeline.middleware] method=GET path=/api/health request_id=a3f2b1c9
2026-04-12T10:30:15Z [info] request_completed [rag_pipeline.middleware] method=GET path=/api/health status=200 duration_ms=12.3 request_id=a3f2b1c9
```

Each line has a timestamp, log level, event name, logger, and a `request_id` that ties all log lines from one request together.

Stop the server (Ctrl+C) before the next step.

### 2. Switch to JSON output for production

```bash
APP_ENV=prod uv run uvicorn rag_pipeline.api:app --port 8000 &
sleep 2

curl -s http://localhost:8000/api/health > /dev/null

kill %1 2>/dev/null
```

The server terminal now shows one JSON object per line instead of colored text:

```json
{"event":"request_started","method":"GET","path":"/api/health","request_id":"...","timestamp":"...","level":"info","logger":"rag_pipeline.middleware"}
```

This format is what log aggregators like CloudWatch, Datadog, and ELK expect - each field is searchable and filterable.

### 3. Verify X-Request-ID in response headers

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 &
sleep 2

# Check that the response includes X-Request-ID
curl -sv http://localhost:8000/api/health 2>&1 | grep -i x-request-id
# Expected: < x-request-id: <some-hex-string>

kill %1 2>/dev/null
```

The middleware generates a unique ID for every request and returns it in the response header. Clients can log this ID for bug reports.

### 4. Send a custom request ID (simulating a load balancer)

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 &
sleep 2

curl -s -H "X-Request-ID: my-trace-123" http://localhost:8000/api/health > /dev/null

kill %1 2>/dev/null
```

Check the server logs - you should see `request_id=my-trace-123` instead of a generated ID. The middleware respects incoming X-Request-ID headers so traces can span load balancers and services.

### 5. Observe error handler logging

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 &
sleep 2

# Request a non-existent document
curl -s http://localhost:8000/api/v1/documents/nonexistent/file
# Returns: {"detail": "Document not found"}

# Check server logs - the request_completed line shows status=404 and duration_ms
# The request_id ties the 404 to the specific request

kill %1 2>/dev/null
```

### 6. Trace a full chat request through the logs

If you have API keys configured in `.env`:

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

In a separate terminal:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is this document about?"}'
```

In the server logs, look for lines sharing the same `request_id`:
- `request_started` - method, path
- `chat_started` - question length, scoped docs
- `chat_complete` - source count, answer length
- `request_completed` - status code, total duration_ms

This is the full lifecycle of one request, traceable by a single ID.

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
```

---

## Key Takeaways

- **Structured logging** (structlog) replaces print/unstructured logs with key-value pairs that log aggregators can parse
- **Request ID middleware** assigns a unique ID to every request - all log lines in that request share it
- **contextvars** makes the request_id automatic - log from any module and it appears without passing it around
- **Environment-aware formatting** - dev gets readable colored output, prod gets JSON lines

**Next:** `git checkout 03-testing` - unit tests, integration tests, and RAG evaluations.
