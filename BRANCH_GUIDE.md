# Branch 12: Monitoring (LangSmith)

**Environment:** STAGING
**Previous Branch:** `11-observability`
**Next Branch:** `13-secrets-management`

---

## What Changed From Branch 11

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/tracing.py` | **NEW** — LangSmith tracing setup with `wrap_openai()` + `@traceable` |
| `src/rag_pipeline/embedding/openai_embedder.py` | Wrapped OpenAI client with LangSmith tracing |
| `src/rag_pipeline/generation/generator.py` | Wrapped generation calls with `@traceable` |
| `src/rag_pipeline/pipeline.py` | Added `@traceable` to `ingest()` and `ask()` |
| `src/rag_pipeline/config.py` | Added `langsmith_tracing`, `langsmith_api_key`, `langsmith_project` settings |
| `tests/unit/test_tracing.py` | **NEW** — Tracing setup and initialization tests |
| `.env.example` | Added LANGSMITH_TRACING, LANGSMITH_API_KEY, LANGSMITH_PROJECT |
| `pyproject.toml` | Added `langsmith` dependency |

---

## Commands to Run

```bash
# 1. Switch to this branch
git checkout 12-monitoring
uv sync

# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 2. Show the tracing module
cat src/rag_pipeline/tracing.py
```

### Set up LangSmith (free tier)

```bash
# 1. Sign up at https://smith.langchain.com
# 2. Create an API key
# 3. Set environment variables:
export LANGSMITH_TRACING=true
export LANGSMITH_API_KEY="lsv2_pt_..."  # pragma: allowlist secret
export LANGSMITH_PROJECT="documind-staging"
```

### Run the app with tracing enabled

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 --reload

# Make some requests
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is this document about?"}'

# Now go to https://smith.langchain.com and see the trace!
```

### Start the frontend (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### What appears in LangSmith

> Show students the LangSmith dashboard:
>
> 1. **Full trace tree:** HTTP request -> retrieval -> embedding -> LLM call -> response
> 2. **Exact prompts:** System prompt + user prompt sent to OpenAI
> 3. **Token counts:** Input tokens, output tokens, total cost
> 4. **Latency breakdown:** How long each step took
> 5. **Error traces:** If something failed, exactly where and why

### Show the tracing code

```bash
# The wrapping is minimal:
grep -n "wrap_openai\|@traceable" src/rag_pipeline/tracing.py src/rag_pipeline/pipeline.py
```

```python
# In tracing.py:
from langsmith.wrappers import wrap_openai
client = wrap_openai(OpenAI())  # wraps ALL OpenAI calls automatically

# In pipeline.py:
from langsmith import traceable
@traceable(name="rag_pipeline.ask")
def ask(self, question):  # every call traced end-to-end
```

> "Two lines of code and you get full observability into every LLM call. You can see exactly what prompts were sent, what the model returned, how much it cost, and how long it took."

### Run tests

```bash
uv run pytest tests/unit/test_tracing.py -v
```

### Cleanup (before switching branches)

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Why LangSmith (not just Prometheus)?

| Feature | Prometheus (Branch 11) | LangSmith (This Branch) |
|---------|----------------------|------------------------|
| Request count/latency | Yes | No |
| Exact prompts sent | No | Yes |
| LLM response content | No | Yes |
| Token-level cost | Estimated | Exact |
| Trace tree (call hierarchy) | No | Yes |
| Prompt debugging | No | Yes |

> "Prometheus tells you 'LLM calls are slow.' LangSmith tells you 'THIS specific prompt with THESE inputs took 3 seconds and cost $0.02 because the context was too long.'"

---

## Teaching Summary

> "For LLM apps, standard monitoring isn't enough. You need to see the actual prompts, responses, and token usage. LangSmith gives you that with two lines of code. When a user says 'the answer was wrong,' you can pull up the exact trace and see what happened."

**Next:** `git checkout 13-secrets-management` — Pluggable secrets backends + AWS staging deploy.
