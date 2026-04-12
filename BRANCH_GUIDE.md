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

```bash
# 1. Switch to this branch
git checkout 00-prototype

# 2. Install dependencies
uv sync

# 3. Start the backend
uv run uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000 --reload

# 4. (In another terminal) Start the frontend
cd frontend && npm install && npm run dev
# Open http://localhost:5173

# 5. Test the API manually
curl http://localhost:8000/api/health | python -m json.tool

curl -X POST http://localhost:8000/upload \
  -F "file=@uploads/sample.pdf"

curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is this document about?"}'
```

---

## Problems to Discuss

### Problem 1: Secrets committed to the repo

```bash
cat .env
# OPENAI_API_KEY=sk-i7iy...   <-- real API key in plain text!
```

**Why it's bad:** Anyone who clones this repo (or has read access) gets your API keys. Bots scrape GitHub for leaked keys. Your OpenAI bill could spike to thousands of dollars overnight.

**What production does:** Use environment variables, secret managers (AWS Secrets Manager, GCP Secret Manager, HashiCorp Vault), or `.env` files that are `.gitignore`d.

---

### Problem 2: Config via raw `os.getenv()` — no type safety

```python
# src/rag_pipeline/config.py
chunk_size_tokens=int(os.getenv("CHUNK_SIZE_TOKENS", "500"))
```

**Why it's bad:** If someone sets `CHUNK_SIZE_TOKENS=abc`, the app crashes at runtime with a raw Python `ValueError`. No friendly error message. No validation at startup.

**What production does:** Use `pydantic-settings` which auto-parses env vars, validates types, and fails fast at startup with clear error messages.

---

### Problem 3: No environment concept

```python
# There's no way to say "I'm in dev" vs "I'm in staging" vs "I'm in prod"
# Same config everywhere
```

**Why it's bad:** You can't have debug logging in dev and JSON logging in prod. You can't have different database URLs. You can't disable expensive features in dev.

**What production does:** An `Environment` enum (dev/qa/staging/prod) that drives behavior — log format, auth enforcement, debug mode, allowed CORS origins.

---

### Problem 4: `load_dotenv()` runs at import time

```python
from dotenv import load_dotenv
load_dotenv()  # runs when ANY module imports config.py
```

**Why it's bad:** In production, secrets come from cloud secret managers or container environment — not from a `.env` file. Silently loading `.env` can override production secrets with stale local values.

**What production does:** Only load `.env` in development. In prod, rely on the deployment platform to inject environment variables.

---

### Problem 5: Secrets have empty string defaults — no fail-fast

```python
openai_api_key=os.getenv("OPENAI_API_KEY", "").strip()
```

**Why it's bad:** If you forget to set `OPENAI_API_KEY`, the app starts fine — it only fails when the first user makes a request. By then your monitoring is also probably not set up, so you don't even know.

**What production does:** Validate required config at startup. If a required key is missing, crash immediately with a clear message. It's better to fail at deploy time than at request time.

---

### Problem 6: `validate_basic()` exists but is never enforced

```python
def validate_basic(self) -> tuple[bool, list[str]]:
    # This is only called in the health endpoint — NOT at startup
```

**Why it's bad:** Validation code exists but it's opt-in. Nobody calls it during initialization. The app happily starts with empty API keys.

**What production does:** Validation is automatic — `pydantic-settings` validates on construction. If it's invalid, the app doesn't start.

---

### Problem 7: Zero tests

```bash
find tests/ -name "*.py" -type f
# (nothing — completely empty)
```

**Why it's bad:** You have no idea if a code change breaks something. Every deploy is "push and pray."

---

### Problem 8: No logging

```bash
grep -r "import logging\|import structlog\|logger" src/
# (nothing)
```

**Why it's bad:** When something breaks at 2am, you have zero visibility. No request tracing, no error context, nothing.

---

### Problem 9: No Docker, no CI/CD, no auth

```bash
ls Dockerfile 2>/dev/null || echo "No Dockerfile"
ls .github/ 2>/dev/null || echo "No GitHub Actions"
grep -n "auth\|token\|jwt" src/rag_pipeline/api.py || echo "No auth"
```

**Why it's bad:** "Works on my machine" is not a deployment strategy. Anyone on the internet can call your API and burn your OpenAI credits.

---

## Teaching Summary

> "This is what a typical hackathon/prototype looks like. It works on your laptop. The moment you try to put it in front of real users, you're in trouble. Over the next 16 branches, we transform this into something you'd actually deploy at work."

**Next:** `git checkout 01-config-and-structure` — We fix the config with Pydantic-settings, add environment support, and create custom exceptions.
