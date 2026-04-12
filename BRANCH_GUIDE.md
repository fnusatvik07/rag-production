# Branch 00: The Raw Prototype

**Environment:** None (local only)
**Previous Branch:** None — this is the starting point
**Next Branch:** `01-config-and-structure`

---

## What's On This Branch

A working RAG application with zero production features:

```
src/rag_pipeline/
├── api.py               ← FastAPI (no versioning, no middleware)
├── cli.py               ← CLI entry point
├── config.py            ← os.getenv() with dotenv (no validation)
├── models.py            ← Pydantic request/response models
├── pipeline.py          ← RagPipeline (ingest + ask + health)
├── embedding/
│   └── openai_embedder.py   ← OpenAI ada-002 embeddings
├── generation/
│   └── generator.py         ← GPT-4o-mini answer generation
├── ingestion/
│   ├── chunker.py           ← Token-based text chunking
│   └── document_loader.py   ← PDF/TXT/MD file loading
├── retrieval/
│   └── retriever.py         ← Vector similarity search
└── vectorstore/
    └── milvus_store.py      ← Milvus/Zilliz Cloud storage

frontend/                ← React 19 + TypeScript chat UI
.env                     ← API keys in plain text (!)
```

---

## Commands to Run

### Setup

```bash
# Switch to this branch
git checkout 00-prototype

# Install dependencies
uv sync

# Kill any existing processes on the ports (safe to run even if nothing is running)
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

### Start the backend (Terminal 1)

```bash
uv run uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000 --reload
```

### Start the frontend (Terminal 2)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173 in the browser
```

### Test the API (Terminal 3)

```bash
# Health check
curl http://localhost:8000/api/health | python -m json.tool

# List documents
curl http://localhost:8000/api/documents | python -m json.tool

# Upload the test PDF
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@tests/fixtures/test.pdf"

# Ask a question
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is this document about?"}'
```

> **Note:** This branch has no `/v1/` prefix — all routes are under `/api/` directly.
> Branch 01 introduces API versioning (`/api/v1/`).

### Cleanup (before switching branches)

```bash
# Kill backend and frontend
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Problems to Discuss

### Problem 1: Secrets committed to the repo

```bash
cat .env
# OPENAI_API_KEY=sk-...   <-- real API key in plain text!
```

**Scenario:**
- A developer pushes this repo to GitHub (public or private)
- Bots scrape GitHub for leaked API keys within minutes
- The OpenAI bill spikes to thousands of dollars overnight
- Even after deleting the file, the key is still in git history

**Why it's bad:**
- Anyone with read access to the repo gets the API keys
- Rotating a leaked key means updating every deployment that uses it
- Git history is permanent — `git rm` does not erase past commits

**What production does:**
- Environment variables injected by the deployment platform
- Secret managers (AWS Secrets Manager, GCP Secret Manager, HashiCorp Vault)
- `.env` files that are `.gitignore`d — never committed

---

### Problem 2: Config via raw `os.getenv()` — no type safety

`os.getenv()` always returns a string. The code manually converts types:

```python
# src/rag_pipeline/config.py
chunk_size_tokens=int(os.getenv("CHUNK_SIZE_TOKENS", "500"))
openai_api_key=os.getenv("OPENAI_API_KEY", "").strip()
```

**Scenario — bad type:**
- Someone sets `CHUNK_SIZE_TOKENS=abc` in their environment
- `int("abc")` crashes with a raw Python `ValueError` — at request time, not at startup
- The error message is an ugly traceback, not a helpful "CHUNK_SIZE_TOKENS must be a number"

**Scenario — missing required key:**
- `OPENAI_API_KEY` is not set, so it defaults to `""`
- The app starts fine — no error at boot
- First user sends a question → OpenAI call fails → confused user, no helpful message

**Why it's bad:**
- No validation at startup — problems surface only when a user hits the broken path
- No type conversion safety — raw `int()` / `.strip()` scattered everywhere
- Required fields have empty-string defaults instead of failing fast

**What production does:** Use `pydantic-settings` which:
- Auto-reads env vars and converts types (string → int, etc.)
- Validates at startup — app refuses to boot if config is invalid
- Required fields (no default) must be present or the app crashes immediately with a clear message

---

### Problem 3: No environment concept

```python
# There's no way to say "I'm in dev" vs "I'm in staging" vs "I'm in prod"
# Same config everywhere
```

**Scenario:**
- The app runs the same way locally and in production
- A developer enables debug logging to trace a bug — that debug logging is now also in prod, leaking internal details
- The prod database URL is hardcoded — there's no way to point dev at a separate test database
- An expensive feature (e.g., GPT-4 calls) runs in dev too, burning credits on test requests

**Why it's bad:**
- No way to have colorized logs in dev and JSON logs in prod
- No way to have different database URLs per environment
- No way to toggle features (auth, rate limiting, debug mode) based on where the app is running

**What production does:**
- An `Environment` enum (dev/qa/staging/prod) that drives behavior
- Log format, auth enforcement, debug mode, CORS origins — all change based on the environment
- One codebase, multiple behaviors

---

### Problem 4: `load_dotenv()` runs at import time

```python
from dotenv import load_dotenv
load_dotenv()  # runs when ANY module imports config.py
```

**Scenario:**
- The app is deployed to AWS ECS with secrets injected via Secrets Manager
- A developer left a stale `.env` file inside the Docker image by accident
- `load_dotenv()` silently loads the stale `.env`, overriding the real production secrets
- The app connects to the wrong database or uses an expired API key — silently

**Why it's bad:**
- Runs at import time — any module that imports `config.py` triggers it
- No way to disable it in production
- Stale `.env` values silently override correct environment variables

**What production does:**
- Only load `.env` in development (guarded by an environment check)
- In prod, the deployment platform injects environment variables directly
- No `.env` file in the Docker image — `.dockerignore` excludes it

---

### Problem 5: Secrets have empty string defaults — no fail-fast

```python
openai_api_key=os.getenv("OPENAI_API_KEY", "").strip()
```

**Scenario:**
- A new developer clones the repo and runs the app without setting `OPENAI_API_KEY`
- The app boots successfully — no error, no warning
- The developer opens the UI, uploads a document, asks a question
- The request fails with a cryptic OpenAI error: "Invalid API key"
- 5 minutes wasted debugging what could have been caught at startup

**Why it's bad:**
- The app starts with `openai_api_key=""` — no crash, no warning
- Problems only surface when a real user hits the broken code path
- Monitoring is probably not set up either, so nobody knows it's broken

**What production does:**
- Validate required config at startup — if a key is missing, crash immediately
- Clear error message: "OPENAI_API_KEY is required"
- Better to fail at deploy time than at request time

---

### Problem 6: `validate_basic()` exists but is never enforced

```python
def validate_basic(self) -> tuple[bool, list[str]]:
    # This is only called in the health endpoint — NOT at startup
```

**Scenario:**
- A developer writes a `validate_basic()` method that checks for missing keys
- But nobody calls it during app initialization — it only runs if someone hits `/api/health`
- The app starts with `openai_api_key=""` and `milvus_uri=""`
- The validation code is right there in the file — it just never runs when it matters

**Why it's bad:**
- Validation exists but is opt-in — someone has to remember to call it
- The health endpoint calls it, but startup does not
- False sense of security — "we have validation" but it's not enforced

**What production does:**
- Validation is automatic — `pydantic-settings` validates on construction
- If config is invalid, the app does not start — no opt-in required
- Impossible to forget — validation is built into the object creation

---

### Problem 7: Zero tests

```bash
find tests/ -name "*.py" -type f
# (nothing — completely empty)
```

**Scenario:**
- A developer refactors the chunking logic to improve performance
- The change accidentally breaks how page numbers are tracked
- No tests catch it — the code passes review because "it looks fine"
- A week later, users report that source citations point to wrong pages
- Nobody knows which commit broke it — no test ever verified it worked

**Why it's bad:**
- No way to know if a code change breaks something
- Every deploy is "push and pray"
- Refactoring is terrifying — any change could silently break something

---

### Problem 8: No logging

```bash
grep -r "import logging\|import structlog\|logger" src/
# (nothing)
```

**Scenario:**
- The app is deployed and users report "it's slow" or "answers are wrong"
- The on-call engineer SSH-es into the server — there are no logs
- No request IDs, no timestamps, no error context
- The only option is to add `print()` statements, redeploy, and hope to reproduce the issue
- Meanwhile, users keep getting bad responses with zero visibility into why

**Why it's bad:**
- Zero visibility when something breaks
- No request tracing — cannot correlate a user complaint to a specific request
- No structured data — cannot search, filter, or alert on log patterns

---

### Problem 9: No Docker, no CI/CD, no auth

```bash
ls Dockerfile 2>/dev/null || echo "No Dockerfile"
ls .github/ 2>/dev/null || echo "No GitHub Actions"
grep -n "auth\|token\|jwt" src/rag_pipeline/api.py || echo "No auth"
```

**Scenario:**
- The app works on the developer's MacBook with Python 3.11
- A teammate tries to run it on Ubuntu with Python 3.9 — import errors everywhere
- The app is deployed to a server — anyone on the internet can call `/api/chat` with no authentication
- A bot discovers the endpoint and sends thousands of requests — the OpenAI bill hits $500 overnight
- Nobody finds out until the credit card is charged

**Why it's bad:**
- "Works on my machine" is not a deployment strategy — no Docker means environment differences
- No CI/CD means broken code can be pushed to production with no checks
- No auth means anyone can call the API and burn through LLM credits

---

## Teaching Summary

> "This is what a typical hackathon/prototype looks like. It works on a laptop. The moment it goes in front of real users — trouble. Over the next 16 branches, this gets transformed into something that's actually deployable at work."

**Next:** `git checkout 01-config-and-structure` — Config gets fixed with Pydantic-settings, environment support, and custom exceptions.
