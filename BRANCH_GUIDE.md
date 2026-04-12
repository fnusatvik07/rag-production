# Branch 01: Config & Structure

**Previous Branch:** `00-prototype`
**Next Branch:** `02-logging-and-error-handling`

---

## What Changed From Branch 00

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/config.py` | Replaced `@dataclass` + manual `os.getenv()` with pydantic-settings `BaseSettings`, added `Environment` enum (dev/qa/staging/prod) |
| `src/rag_pipeline/exceptions.py` | **NEW** - Custom exception hierarchy: `RAGPipelineError`, `ConfigurationError`, `DocumentNotFoundError`, `IngestionError`, `VectorStoreError` |
| `src/rag_pipeline/api.py` | Moved endpoints to `/api/v1/` via `APIRouter`, added exception handlers mapping custom exceptions to HTTP status codes |
| `frontend/src/api/client.ts` | Updated `BASE` from `/api` to `/api/v1` |
| `pyproject.toml` | Added `pydantic-settings>=2.0` |
| `.env.example` | Added `APP_ENV=dev` |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 01-config-and-structure
uv sync

# Copy .env.example and fill in your keys
cp .env.example .env
# Edit .env with your OPENAI_API_KEY, MILVUS_URI, MILVUS_TOKEN

# Kill anything on port 8000
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
```

---

## Try It

### 1. Verify pydantic-settings validates config at startup

```bash
# Start the server with a bad env var - pydantic rejects it immediately
APP_ENV=bogus uv run uvicorn rag_pipeline.api:app --port 8000
# Expected: ValidationError - 'bogus' is not a valid Environment value
```

### 2. Confirm the Environment enum and type-safe config

```bash
uv run python -c "
from rag_pipeline.config import Settings, Environment
s = Settings()
print(f'Environment: {s.app_env}')
print(f'Valid envs: {[e.value for e in Environment]}')
print(f'Type-safe: {isinstance(s.app_env, Environment)}')
ok, errors = s.validate_basic()
print(f'Config valid: {ok}')
if errors:
    print(f'Missing: {errors}')
"
# Expected: Environment: dev, valid envs: ['dev', 'qa', 'staging', 'prod']
```

### 3. Start the server and verify API versioning

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 &
sleep 2

# Health endpoint - unversioned (load balancers expect a fixed path)
curl -s http://localhost:8000/api/health | python3 -m json.tool

# Versioned endpoint - /api/v1/documents
curl -s http://localhost:8000/api/v1/documents | python3 -m json.tool

# Old path returns 404 - correctly removed
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/documents
# Expected: 404

kill %1 2>/dev/null
```

### 4. Inspect the exception hierarchy

```bash
uv run python -c "
from rag_pipeline.exceptions import (
    RAGPipelineError, ConfigurationError, DocumentNotFoundError,
    IngestionError, VectorStoreError
)
for exc_class in [ConfigurationError, DocumentNotFoundError, IngestionError, VectorStoreError]:
    try:
        raise exc_class('test')
    except RAGPipelineError as e:
        print(f'{exc_class.__name__} caught by RAGPipelineError: {e}')
"
# All four are caught by the base class
```

### 5. Verify exception handlers return correct HTTP codes

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 &
sleep 2

# Non-existent document - returns 404 via DocumentNotFoundError handler
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/v1/documents/nonexistent/file
# Expected: 404

kill %1 2>/dev/null
```

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 stopped"
```

---

## Key Takeaways

- **pydantic-settings** validates config at startup - bad values crash immediately instead of failing silently mid-request
- **Environment enum** lets code branch on `dev`/`qa`/`staging`/`prod` - useful for toggling debug logging, auth, etc.
- **Custom exceptions** map to HTTP status codes via FastAPI exception handlers - no try/except in every endpoint
- **API versioning** (`/api/v1/`) lets you introduce `/v2/` later without breaking existing clients

**Next:** `git checkout 02-logging-and-error-handling` - structured JSON logging and request ID tracing.
