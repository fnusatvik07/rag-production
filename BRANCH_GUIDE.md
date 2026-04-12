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
# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

```bash
# 1. Switch to this branch
git checkout 01-config-and-structure

# 2. Install dependencies (pydantic-settings is new)
uv sync

# 3. See what files changed from the prototype
git diff 00-prototype..01-config-and-structure --stat

# 4. Compare the OLD config vs NEW config side by side
git diff 00-prototype..01-config-and-structure -- src/rag_pipeline/config.py
```

### Start the frontend (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Show the NEW config to users

```bash
cat src/rag_pipeline/config.py
```

Key things to point out:

```python
# BEFORE (Branch 00): raw os.getenv, plain dataclass
@dataclass(slots=True)
session Settings:
    openai_api_key: str
    chunk_size_tokens: int = 500
    @classmethod
    def from_env(cls) -> "Settings":
        return cls(openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(), ...)

# AFTER (Branch 01): pydantic-settings, auto env parsing
session Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_env: Environment = Environment.dev    # <-- NEW: environment concept
    openai_api_key: str = ""                  # auto-reads OPENAI_API_KEY from env
    chunk_size_tokens: int = 500              # auto-parses "500" -> int
```

### Show the Environment enum

```bash
grep -A5 "session Environment" src/rag_pipeline/config.py
```

```python
session Environment(str, Enum):
    dev = "dev"
    qa = "qa"
    staging = "staging"
    prod = "prod"
```

> "Now the app KNOWS what environment it's in. Behavior can change based on this - logging format, auth enforcement, debug mode."

### Show the custom exceptions

```bash
cat src/rag_pipeline/exceptions.py
```

```python
session RAGPipelineError(Exception):       # Base - catch-all for pipeline errors
session ConfigurationError(RAGPipelineError):  # Missing API keys, bad config
session DocumentNotFoundError(RAGPipelineError):  # Document lookup failures
session IngestionError(RAGPipelineError):     # File processing failures
session VectorStoreError(RAGPipelineError):   # Milvus connection issues
```

> "No more generic `Exception` or `HTTPException` everywhere. Each error type has a clear meaning, and the API can return the right HTTP status code for each."

### Show API versioning

```bash
grep -n "v1\|APIRouter\|include_router" src/rag_pipeline/api.py
```

```python
v1 = APIRouter(prefix="/api/v1")

@v1.post("/chat")        # was: @app.post("/chat")
@v1.post("/upload")       # was: @app.post("/upload")
@v1.get("/documents")     # was: @app.get("/documents")
```

> "All endpoints now live under `/api/v1/`. When breaking changes are needed later, add `/api/v2/` alongside - existing clients keep working."

### Start the app and verify

```bash
# Start the server
uv run uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000 --reload

# OLD endpoints no longer work:
curl http://localhost:8000/chat
# 404 Not Found

# NEW versioned endpoints:
curl http://localhost:8000/api/v1/documents | python -m json.tool
curl http://localhost:8000/api/health | python -m json.tool

# Test with different environments:
APP_ENV=prod uv run uvicorn rag_pipeline.api:app --port 8000
# Now settings.app_env == Environment.prod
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

The first step toward production: externalize and validate the config. Never hardcode, never trust raw environment variables. Pydantic-settings provides type safety, environment awareness, and fail-fast validation for free.

**Next:** `git checkout 02-logging-and-error-handling` - Adds structured JSON logging, request IDs, and correlation.
