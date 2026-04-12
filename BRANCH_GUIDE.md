# Branch 01: Config & Structure

**Environment:** DEV
**Previous Branch:** `00-prototype`
**Next Branch:** `02-logging-and-error-handling`

---

## What Changed From Branch 00

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/config.py` | Replaced `dataclass` + `os.getenv()` with `pydantic-settings BaseSettings` + `Environment` enum |
| `src/rag_pipeline/exceptions.py` | **NEW** - Custom exception hierarchy |
| `src/rag_pipeline/api.py` | Added API versioning (`/api/v1/`), `APIRouter`, error handlers |
| `frontend/src/api/client.ts` | Updated to use `/api/v1/` prefix |
| `pyproject.toml` | Added `pydantic-settings` dependency |
| `.env.example` | Added `APP_ENV` variable |

---

## Commands to Run

### Setup

```bash
# Switch to this branch
git checkout 01-config-and-structure
uv sync

# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

### See what changed from the prototype

```bash
# File-level diff
git diff 00-prototype..01-config-and-structure --stat

# Compare old config vs new config side by side
git diff 00-prototype..01-config-and-structure -- src/rag_pipeline/config.py
```

### 1. Config - before vs after

Branch 00 used raw `os.getenv()` with manual type casting:

```bash
# See the old config (from branch 00)
git show 00-prototype:src/rag_pipeline/config.py | head -40
```

Branch 01 uses `pydantic-settings` with automatic validation:

```bash
# See the new config
cat src/rag_pipeline/config.py
```

Key differences to notice:
- `BaseSettings` replaces `dataclass` - env vars are read and validated automatically
- `Environment` enum (dev/qa/staging/prod) - the app now knows where it's running
- `SettingsConfigDict(env_file=".env")` replaces `load_dotenv()` at import time
- Type validation happens at startup, not at request time

### 2. Custom exceptions

```bash
cat src/rag_pipeline/exceptions.py
```

Each error type maps to a specific HTTP status code in the API:
- `ConfigurationError` - 500 (server misconfigured)
- `DocumentNotFoundError` - 404
- `IngestionError` - 500 (file processing failed)
- `VectorStoreError` - 503 (Milvus unavailable)

### 3. API versioning

```bash
# See the versioned routes
grep -n "v1\|APIRouter\|include_router" src/rag_pipeline/api.py
```

All endpoints now live under `/api/v1/`. This makes it possible to add `/api/v2/` later without breaking existing clients.

### 4. Try it - start the backend

```bash
uv run uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Try it - test the versioned API

```bash
# Old routes no longer work (404):
curl http://localhost:8000/api/documents
# {"detail":"Not Found"}

# New versioned routes:
curl http://localhost:8000/api/health | python3 -m json.tool
curl http://localhost:8000/api/v1/documents | python3 -m json.tool

# Upload and chat
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@tests/fixtures/test.pdf"

curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is this document about?"}'
```

### 6. Try it - environment switching

```bash
# Stop the server (Ctrl+C), then restart with a different environment:
APP_ENV=prod uv run uvicorn rag_pipeline.api:app --port 8000
# The app now runs in "prod" mode - settings.app_env == Environment.prod
```

### 7. Try it - type validation at startup

```bash
# Stop the server, then try setting an invalid type:
CHUNK_SIZE_TOKENS=abc uv run uvicorn rag_pipeline.api:app --port 8000
# Pydantic refuses to start - clear error message instead of a runtime crash
```

### Start the frontend (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Cleanup (before switching branches)

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## What This Branch Fixed From Branch 00

| Problem in Branch 00 | How Branch 01 Fixes It |
|---|---|
| Raw `os.getenv()` with manual type casting | `pydantic-settings` auto-reads env vars, auto-casts types |
| No environment concept | `Environment` enum: dev/qa/staging/prod |
| `load_dotenv()` at import time | `SettingsConfigDict(env_file=".env")` - controlled, configurable |
| Generic exceptions only | Custom hierarchy: `RAGPipelineError` -> specific subtypes |
| No API versioning | `APIRouter(prefix="/api/v1")` - future-proof API |
| `int(os.getenv("X", "500"))` crashes silently | Pydantic validates types automatically at startup |

---

## What's Still Missing (Fixed in Later Branches)

- No logging yet (Branch 02)
- No tests yet (Branch 03)
- No pre-commit hooks (Branch 04)
- No Docker (Branch 06)
- No auth (Branch 08)

---

## Summary

Config is now externalized and validated. `pydantic-settings` provides type safety, environment awareness, and fail-fast validation. Custom exceptions give the API meaningful error responses instead of generic 500s.

**Next:** `git checkout 02-logging-and-error-handling` - Adds structured JSON logging, request IDs, and correlation.
