# Branch Tasks

## `01-config-and-structure`

### What was done

- [x] **Pydantic-settings config** — Replaced `@dataclass` + `os.getenv()` with `pydantic_settings.BaseSettings`. Config now auto-reads `.env`, validates types, and supports an `Environment` enum (`dev`, `qa`, `staging`, `prod`) via `APP_ENV`.
- [x] **Custom exceptions** — Created `src/rag_pipeline/exceptions.py` with a hierarchy: `RAGPipelineError` (base), `ConfigurationError`, `DocumentNotFoundError`, `IngestionError`, `VectorStoreError`.
- [x] **FastAPI exception handlers** — Registered handlers on the app that map each custom exception to the appropriate HTTP status code (404, 500, 503).
- [x] **API versioning** — Moved all endpoints (except health) to `/api/v1/` using `APIRouter(prefix="/api/v1")`. Health stays at `/api/health` (unversioned, standard practice).
- [x] **Frontend updated** — Changed `api/client.ts` `BASE` from `/api` to `/api/v1`. Health call hardcoded to `/api/health`.
- [x] **Render deployment config** — Added `render.yaml` (Render blueprint) and `build.sh` for the build step. Health check pointed at `/api/health`.
- [x] **Dependencies** — Added `pydantic-settings>=2.0` to `pyproject.toml`.
- [x] **`.env.example`** — Added `APP_ENV=dev` variable.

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
