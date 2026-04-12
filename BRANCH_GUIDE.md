# Branch 12: Monitoring (LangSmith)

**Environment:** STAGING
**Previous Branch:** `11-observability`
**Next Branch:** `13-secrets-management`

---

## What Changed From Branch 11

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/tracing.py` | New - LangSmith tracing setup with `configure_tracing()` |
| `src/rag_pipeline/embedding/openai_embedder.py` | Wrapped OpenAI client with LangSmith tracing |
| `src/rag_pipeline/generation/generator.py` | Wrapped generation calls with `@traceable` |
| `src/rag_pipeline/pipeline.py` | Added `@traceable` to `ingest()` and `ask()` |
| `src/rag_pipeline/config.py` | Added `langsmith_tracing`, `langsmith_api_key`, `langsmith_project` settings |
| `tests/unit/test_tracing.py` | New - tracing setup and initialization tests |
| `.env.example` | Added LANGSMITH_TRACING, LANGSMITH_API_KEY, LANGSMITH_PROJECT |
| `pyproject.toml` | Added `langsmith` dependency |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 12-monitoring
uv sync

lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

### Set up LangSmith

1. Sign up at https://smith.langchain.com (free tier available)
2. Create an API key from the Settings page
3. Export the environment variables:

```bash
export LANGSMITH_TRACING=true
export LANGSMITH_API_KEY="lsv2_pt_your_key_here"
export LANGSMITH_PROJECT="documind-staging"
```

Start the server:

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

---

## Try It

### 1. Make a chat request with tracing enabled

```bash
curl -s -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is this document about?"}' | python3 -m json.tool
```

The response comes back normally, but behind the scenes the entire call chain is traced to LangSmith.

### 2. Check the LangSmith dashboard

Open https://smith.langchain.com and navigate to the `documind-staging` project. You will see a trace entry for the request you just made. Click it to see:

- The full trace tree: HTTP request -> retrieval -> embedding -> LLM call -> response
- Exact prompts sent to OpenAI (system prompt + user message + retrieved context)
- Token counts for input and output
- Latency breakdown for each step
- Cost estimate per request

### 3. Make several requests and compare traces

```bash
curl -s -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What risks are mentioned?"}'

curl -s -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Summarize the key findings"}'
```

In LangSmith, compare the traces side by side. Different questions retrieve different context chunks and may have different token counts and costs.

### 4. See the tracing code

```bash
grep -n "wrap_openai\|@traceable\|configure_tracing" \
  src/rag_pipeline/tracing.py \
  src/rag_pipeline/pipeline.py \
  src/rag_pipeline/generation/generator.py
```

The integration is minimal - `configure_tracing()` sets environment variables at startup, `wrap_openai()` wraps the OpenAI client, and `@traceable` decorates pipeline functions. Two patterns that give full end-to-end visibility.

### 5. Run without LangSmith to verify graceful fallback

```bash
LANGSMITH_TRACING=false uv run uvicorn rag_pipeline.api:app --port 8000
```

The server logs show `tracing_disabled`. The app works identically - tracing adds zero overhead when disabled.

### 6. Run the tracing tests

```bash
uv run pytest tests/unit/test_tracing.py -v
```

---

## Frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Send messages through the chat UI, then check the LangSmith dashboard to see each conversation turn traced with full prompt and response details.

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Summary

This branch adds LangSmith tracing so every LLM call is recorded with its full prompt, response, token count, latency, and cost. Where Prometheus (Branch 11) gives you aggregate numbers, LangSmith gives you per-request detail - when a user reports a bad answer, you can pull up the exact trace and see what context was retrieved and what the model returned.

**Next:** `git checkout 13-secrets-management` - pluggable secrets backends and AWS staging deployment.
