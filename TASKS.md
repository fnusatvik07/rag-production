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
| **Render deployment** | Added `render.yaml` (blueprint), `build.sh` (build script), and SPA serving in FastAPI | This is how the app actually gets deployed. See detailed breakdown below. |
| **Dependencies** | Added `pydantic-settings>=2.0` to `pyproject.toml` | Required for the new config system. Declared in `pyproject.toml` so `uv pip install -e .` picks it up everywhere — local dev, CI, and Render builds. |
| **`.env.example` updated** | Added `APP_ENV=dev` | New developers and deployment platforms need to know this variable exists. `.env.example` is the single source of truth for "what env vars does this app need?" |

---

### How Render deployment works

Render is a PaaS (like Heroku) — no Docker needed. We deploy a **single service** that serves both the API and the React frontend.

#### The deploy flow

```
git push
  → Render detects the push (webhook)
  → Reads render.yaml to know what to do
  → Runs build.sh (install deps + build frontend)
  → Starts uvicorn (the start command)
  → Pings /api/health
  → If healthy → deploy is live
  → If unhealthy → automatic rollback to previous version
```

#### `render.yaml` — the blueprint (line by line)

This is the only file Render needs. It replaces all manual dashboard configuration.

```yaml
services:
  - type: web                    # This is an HTTP service (not a worker/cron)
    name: documind-api           # Service name shown in Render dashboard
    runtime: python              # Use Render's native Python — no Docker needed
    buildCommand: ./build.sh     # Script that runs on every deploy
    startCommand: uvicorn rag_pipeline.api:app --host 0.0.0.0 --port $PORT
    #             ↑ $PORT is injected by Render automatically (not 8000 or 9090)
    envVars:
      # --- Secrets: sync:false means "must be set manually in dashboard" ---
      - key: OPENAI_API_KEY
        sync: false              # Never in git. Set once in Render dashboard.
      - key: MILVUS_URI
        sync: false
      - key: MILVUS_TOKEN
        sync: false
      # --- Non-secrets: auto-set on every deploy ---
      - key: APP_ENV
        value: dev               # Our pydantic Environment enum reads this
      - key: PYTHON_VERSION
        value: "3.11.9"          # Tells Render which Python to provision
    healthCheckPath: /api/health # Render pings this after deploy. Non-200 = rollback.
```

| Field | What it does | Why |
|-------|-------------|-----|
| `type: web` | Tells Render this is an HTTP server | Gets a public URL, load balancing, TLS |
| `runtime: python` | Native Python environment, no Docker | Simpler for DEV env — Docker comes in Branch 6 |
| `buildCommand` | Runs `./build.sh` on every deploy | Installs all deps, builds React into static files |
| `startCommand` | Starts uvicorn with `$PORT` | Render injects its own port via `$PORT` — we never hardcode it |
| `sync: false` | Secret env vars | Render knows these are required but won't look for values in the YAML — you set them once in the web dashboard |
| `value: dev` | Non-secret defaults | Auto-set on every deploy, no manual config needed |
| `healthCheckPath` | Post-deploy health check | If `/api/health` returns non-200 after deploy, Render **automatically rolls back** to the last working version |

#### `build.sh` — what runs on every deploy

```bash
#!/usr/bin/env bash
set -o errexit                        # Stop on any error

curl -LsSf https://astral.sh/uv/install.sh | sh   # Install uv directly (no pip)
export PATH="$HOME/.local/bin:$PATH"               # Make uv available
uv pip install -e . --system                       # Install Python deps from pyproject.toml

cd frontend
npm install                           # Install React/TypeScript deps
npm run build                         # Build React → frontend/dist/
cd ..
```

| Step | What happens | Why |
|------|-------------|-----|
| `curl ... install.sh` | Downloads and installs uv directly | No pip dependency. uv is 10-100x faster for dep resolution. |
| `export PATH=...` | Adds uv to the shell path | The curl installer puts uv in `~/.local/bin`, need to make it available for the next command. |
| `uv pip install -e . --system` | Installs all Python packages from `pyproject.toml` | `--system` because Render doesn't use a venv. `-e .` installs our package in editable mode. |
| `npm install` | Installs React/TS dependencies | Needed to build the frontend |
| `npm run build` | Compiles React app → `frontend/dist/` | Produces static HTML/JS/CSS files |

#### How the frontend gets served (no separate hosting)

**Local dev:** Vite runs on `:5173` and proxies `/api/*` to the backend on `:9090`. Two servers.

**On Render:** There's no Vite. FastAPI serves everything from a single process:

```
Request comes in
  ├── /api/health          → health endpoint (unversioned)
  ├── /api/v1/*            → versioned API endpoints
  ├── /assets/*            → static JS/CSS from frontend/dist/assets/
  └── anything else (/)    → frontend/dist/index.html (React SPA handles routing)
```

This is done by the SPA catch-all at the bottom of `api.py`:
- `app.mount("/assets", StaticFiles(...))` serves JS/CSS bundles
- `@app.get("/{full_path:path}")` catches everything else and returns `index.html`
- This only activates when `frontend/dist/` exists (i.e., after `npm run build`)
- In local dev, `frontend/dist/` doesn't exist, so this code is skipped entirely

#### One-time setup on Render

1. Go to [render.com](https://render.com) → **New** → **Blueprint**
2. Connect the GitHub repo (`fnusatvik07/rag-sdlc`)
3. Render auto-reads `render.yaml` and creates the service
4. Go to **Environment** → set the three secrets:
   - `OPENAI_API_KEY` — your OpenAI key
   - `MILVUS_URI` — your Zilliz Cloud endpoint
   - `MILVUS_TOKEN` — your Zilliz API token
5. First deploy triggers automatically

After that, every `git push` = automatic redeploy. No manual action.

---

### Files changed

| File | Change |
|------|--------|
| `src/rag_pipeline/config.py` | Rewritten: dataclass → pydantic-settings `BaseSettings` + `Environment` enum |
| `src/rag_pipeline/exceptions.py` | **NEW** — Custom exception classes |
| `src/rag_pipeline/api.py` | `APIRouter` with `/api/v1` prefix, exception handlers, health stays unversioned, SPA static file serving |
| `frontend/src/api/client.ts` | `BASE` changed to `/api/v1`, health hardcoded to `/api/health` |
| `pyproject.toml` | Added `pydantic-settings>=2.0` dependency |
| `.env.example` | Added `APP_ENV=dev` |
| `render.yaml` | **NEW** — Render deployment blueprint |
| `build.sh` | **NEW** — Render build script (uses uv) |
| `TASKS.md` | **NEW** — This file |

### Verification

- Backend starts and responds on all `/api/v1/*` endpoints
- `/api/health` works (unversioned)
- Old `/api/*` paths return 404 (correctly removed)
- `/api/v1/chat` returns answers with sources (full pipeline working)
- Frontend TypeScript compiles with zero errors
- Frontend production build succeeds
- SPA catch-all serves `index.html` when `frontend/dist/` exists
