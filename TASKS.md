# Branch Tasks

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
