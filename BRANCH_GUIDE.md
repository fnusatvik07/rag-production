# Branch 01: Config & Structure

**Previous Branch:** `00-prototype`
**Next Branch:** `02-logging-and-error-handling`

---

## What This Branch Does

Branch 00 had these config problems:
- `os.getenv()` returns strings - no type validation, crashes at runtime
- No environment concept - same behavior in dev and prod
- `load_dotenv()` runs at import time - can silently override production secrets
- All exceptions are generic `Exception` or `HTTPException` - no structure
- No API versioning - can't evolve the API without breaking clients

This branch replaces the config system with `pydantic-settings` and adds structure to the API.

---

## What Changed

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/config.py` | `@dataclass` + `os.getenv()` -> `pydantic-settings BaseSettings` + `Environment` enum |
| `src/rag_pipeline/exceptions.py` | **NEW** - Exception hierarchy: `RAGPipelineError` base with 4 specific subtypes |
| `src/rag_pipeline/api.py` | Routes moved from `/api/` to `/api/v1/` via `APIRouter`, exception handlers added |
| `frontend/src/api/client.ts` | API base path updated from `/api` to `/api/v1` |
| `pyproject.toml` | Added `pydantic-settings>=2.0` dependency |
| `.env.example` | Added `APP_ENV=dev` |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null
git checkout 01-config-and-structure
uv sync
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

---

## Try It

### 1. See the before/after diff on config.py

This shows exactly what changed from the prototype:

```bash
git diff 00-prototype..01-config-and-structure -- src/rag_pipeline/config.py
```

The old config used `@dataclass` + `os.getenv("CHUNK_SIZE_TOKENS", "500")` with manual `int()` casts.
The new config uses `BaseSettings` - env vars are read and type-validated automatically.

### 2. See how pydantic-settings rejects bad config

In branch 00, setting `CHUNK_SIZE_TOKENS=abc` would crash later at request time.
Now it fails immediately at startup:

```bash
CHUNK_SIZE_TOKENS=abc uv run python -c "from rag_pipeline.config import Settings; Settings()"
```

Expected output - a clear validation error, not a runtime crash:
```
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
chunk_size_tokens
  Input should be a valid integer, unable to parse string as an integer
```

### 3. See how the Environment enum works

The app now knows whether it's running in dev, qa, staging, or prod:

```bash
uv run python -c "
from rag_pipeline.config import Settings, Environment
s = Settings()
print(f'Current environment: {s.app_env}')
print(f'Available environments: {[e.value for e in Environment]}')
"
```

Try setting an invalid environment:
```bash
APP_ENV=bogus uv run python -c "from rag_pipeline.config import Settings; Settings()"
```

This rejects it at startup - not silently defaulting to something wrong.

### 4. See the custom exceptions

```bash
cat src/rag_pipeline/exceptions.py
```

Four specific error types instead of generic `Exception`:
- `ConfigurationError` - missing API keys, bad config
- `DocumentNotFoundError` - document lookup failed
- `IngestionError` - file processing failed
- `VectorStoreError` - Milvus connection issues

Each one maps to an HTTP status code in `api.py`:

```bash
grep -A2 "exception_handler" src/rag_pipeline/api.py
```

### 5. See API versioning in action

Start the backend:
```bash
uv run uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000 --reload
```

In another terminal:
```bash
# Old route (from branch 00) - now returns 404
curl -s http://localhost:8000/api/documents
# {"detail":"Not Found"}

# New versioned route - works
curl -s http://localhost:8000/api/v1/documents | python3 -m json.tool

# Health is unversioned (load balancers expect a fixed path)
curl -s http://localhost:8000/api/health | python3 -m json.tool
```

### 6. Upload and chat using the new /v1/ routes

```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@tests/fixtures/test.pdf"

curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is this document about?"}'
```

### 7. Start the frontend

In a separate terminal:
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

The frontend already uses `/api/v1/` - it connects to the backend through the Vite proxy.

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Summary

The raw `os.getenv()` config is replaced with `pydantic-settings` - type validation at startup, environment awareness (dev/qa/staging/prod), and no more `load_dotenv()` at import time. Custom exceptions give the API structured error handling. API versioning (`/api/v1/`) makes it safe to evolve the API later. See `PRODUCTION_CHECKLIST.md` for overall progress.

**Next:** `git checkout 02-logging-and-error-handling` - structured JSON logging and request ID tracing.
