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
| **Render deployment config** | Added `render.yaml` (blueprint) and `build.sh` (build script) | This is the first step toward real deployment. Render reads `render.yaml` to know how to build and run the app — no manual dashboard clicking needed. See "How Render Deployment Works" below. |
| **Dependencies** | Added `pydantic-settings>=2.0` to `pyproject.toml` | Required for the new config system. Declared in `pyproject.toml` so `pip install -e .` picks it up everywhere — local dev, CI, and Render builds. |
| **`.env.example` updated** | Added `APP_ENV=dev` | New developers and deployment platforms need to know this variable exists. `.env.example` is the single source of truth for "what env vars does this app need?" |

### How Render deployment works

Render is a PaaS (like Heroku) — no Docker needed. Here's the flow:

```
git push → Render detects push → reads render.yaml → runs build.sh → starts the app
```

**Step by step:**

1. **Connect repo to Render** — Go to [render.com](https://render.com) → New → Blueprint → point it at the GitHub repo (`fnusatvik07/rag-sdlc`). Render reads `render.yaml` automatically.

2. **`render.yaml` tells Render everything:**

   | Field | Value | What it does |
   |-------|-------|-------------|
   | `type: web` | Web service | Render knows this is an HTTP server, not a background worker |
   | `runtime: python` | Python runtime | Render provisions a Python environment (no Docker) |
   | `buildCommand: ./build.sh` | Build step | Runs on every deploy — installs deps + builds frontend |
   | `startCommand` | `uvicorn rag_pipeline.api:app --host 0.0.0.0 --port $PORT` | How to start the server. `$PORT` is injected by Render automatically |
   | `envVars` with `sync: false` | Secret env vars | Tells Render "these are required but must be set manually in the dashboard" — never committed to git |
   | `envVars` with `value` | Non-secret defaults | `APP_ENV=dev` and `PYTHON_VERSION=3.11.9` are set automatically |
   | `healthCheckPath: /api/health` | Health check | Render pings this endpoint after deploy. If it returns non-200, the deploy is rolled back |

3. **`build.sh` runs on every deploy:**
   ```bash
   pip install --upgrade pip
   pip install -e .              # Installs Python deps from pyproject.toml
   cd frontend && npm install && npm run build   # Builds React frontend
   ```

4. **Auto-deploy trigger** — Once connected, every `git push` to the linked branch auto-triggers a new deploy. No manual action needed.

5. **Secrets setup (one-time)** — In Render dashboard → Environment, set:
   - `OPENAI_API_KEY` — your OpenAI key
   - `MILVUS_URI` — your Zilliz Cloud endpoint
   - `MILVUS_TOKEN` — your Zilliz API token

   These are marked `sync: false` in `render.yaml` meaning "required, but don't store in git."

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/config.py` | Rewritten: dataclass → pydantic-settings `BaseSettings` + `Environment` enum |
| `src/rag_pipeline/exceptions.py` | **NEW** — Custom exception classes |
| `src/rag_pipeline/api.py` | `APIRouter` with `/api/v1` prefix, exception handlers, health stays unversioned |
| `frontend/src/api/client.ts` | `BASE` changed to `/api/v1`, health hardcoded to `/api/health` |
| `pyproject.toml` | Added `pydantic-settings>=2.0` dependency |
| `.env.example` | Added `APP_ENV=dev` |
| `render.yaml` | **NEW** — Render deployment blueprint |
| `build.sh` | **NEW** — Render build script |
| `TASKS.md` | **NEW** — This file |

### Verification

- Backend starts and responds on all `/api/v1/*` endpoints
- `/api/health` works (unversioned)
- Old `/api/*` paths return 404 (correctly removed)
- `/api/v1/chat` returns answers with sources (full pipeline working)
- Frontend TypeScript compiles with zero errors
- Frontend production build succeeds
