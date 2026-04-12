# Branch 15: LLM Fallback & Retry

**Environment:** PROD
**Previous Branch:** `14-cloud-deployment`
**Next Branch:** `16-production-hardening`

---

## What Changed From Branch 14

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/llm/provider.py` | **NEW** - ABC-based provider abstraction: OpenAI, Anthropic, LocalFallback |
| `src/rag_pipeline/llm/retry.py` | **NEW** - Retry with exponential backoff + jitter |
| `src/rag_pipeline/llm/circuit_breaker.py` | **NEW** - Circuit breaker: CLOSED -> OPEN -> HALF_OPEN |
| `src/rag_pipeline/llm/fallback.py` | **NEW** - FallbackChain: tries providers in order with per-provider breakers |
| `src/rag_pipeline/generation/generator.py` | **REWRITTEN** - Uses FallbackChain instead of direct OpenAI client |
| `src/rag_pipeline/pipeline.py` | Builds ordered provider list from config |
| `src/rag_pipeline/config.py` | Added `anthropic_api_key`, `llm_fallback_enabled`, circuit breaker settings |
| `tests/unit/test_provider.py` | **NEW** - 10 tests for all three providers |
| `tests/unit/test_retry.py` | **NEW** - 8 tests for retry behavior |
| `tests/unit/test_circuit_breaker.py` | **NEW** - 10 tests for state transitions |
| `tests/unit/test_fallback.py` | **NEW** - 10 tests for fallback chain |
| `tests/unit/test_generator.py` | **NEW** - 6 tests for rewritten generator |
| `pyproject.toml` | Added `anthropic` dependency |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 15-llm-fallback-and-retry
uv sync

lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

---

## Try It

### 1. Look at the LLM module structure

```bash
find src/rag_pipeline/llm/ -name "*.py" | sort
```

Four files: `provider.py` (ABC + OpenAI/Anthropic/Local implementations), `retry.py` (exponential backoff with jitter), `circuit_breaker.py` (CLOSED/OPEN/HALF_OPEN state machine), and `fallback.py` (orchestrates providers with retry + breakers).

### 2. Run the full resilience test suite

```bash
uv run pytest tests/unit/test_provider.py tests/unit/test_retry.py \
  tests/unit/test_circuit_breaker.py tests/unit/test_fallback.py \
  tests/unit/test_generator.py -v
```

44 tests pass. They cover provider abstraction, retry behavior on transient errors, circuit breaker state transitions, and the fallback chain trying providers in order.

### 3. Start the server and send a normal request

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

In another terminal:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is this document about?"}'
```

The response comes from OpenAI (the primary provider). Check the server logs - you will see `provider=openai`.

### 4. Simulate OpenAI failure - watch it fall back to Anthropic

Stop the server, then restart with a broken OpenAI key but a valid Anthropic key:

```bash
OPENAI_API_KEY=sk-broken-key \
ANTHROPIC_API_KEY=your-anthropic-key-here \
LLM_FALLBACK_ENABLED=true \
  uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

Send the same request:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is this document about?"}'
```

The server logs will show `provider_failed provider=openai` followed by `fallback_provider_used provider=anthropic`. The response still comes through - from Anthropic instead of OpenAI. The user never sees the failure.

### 5. Simulate all providers failing - graceful degradation

```bash
OPENAI_API_KEY=sk-broken-key \
ANTHROPIC_API_KEY=sk-broken-key \
LLM_FALLBACK_ENABLED=true \
  uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is this document about?"}'
```

After OpenAI and Anthropic both fail, the `LocalFallbackProvider` kicks in and returns a polite message: "I'm currently unable to generate an AI response because all LLM providers are temporarily unavailable." The app stays alive instead of returning a 500.

### 6. Observe the circuit breaker in action

The circuit breaker tracks consecutive failures per provider. After 5 failures (configurable via `LLM_CIRCUIT_FAILURE_THRESHOLD`), the circuit opens and the provider is skipped entirely - no more timeout waits. After `LLM_CIRCUIT_RECOVERY_TIMEOUT` seconds (default 60), the breaker enters HALF_OPEN state and allows one test request through. If it succeeds, the circuit closes and normal traffic resumes.

Run the circuit breaker tests to see the state transitions:

```bash
uv run pytest tests/unit/test_circuit_breaker.py -v
```

### 7. Observe retry with exponential backoff

The retry module retries transient errors (RateLimitError, APITimeoutError, InternalServerError) with increasing delays: 1s, 2s, 4s (plus random jitter). The jitter prevents thundering herd - if 1000 clients all retry at the same time, the retries would amplify the problem.

```bash
uv run pytest tests/unit/test_retry.py -v
```

---

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 - the chat works as before. The fallback chain is invisible to the frontend. If OpenAI is down, the frontend still gets a response - just from a different provider.

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Summary

LLMs go down. OpenAI has outages, rate limits, and timeouts. This branch adds a three-layer defense: retry with exponential backoff for transient errors, a circuit breaker that fast-fails to avoid waiting on dead providers, and a fallback chain that tries Anthropic when OpenAI is down and returns a graceful degradation message when everything fails.

**Next:** `git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 16-production-hardening`
