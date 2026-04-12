# Branch Tasks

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
