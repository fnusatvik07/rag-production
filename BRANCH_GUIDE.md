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

## Commands to Run

```bash
# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 1. Switch to this branch
git checkout 15-llm-fallback-and-retry
uv sync

# 2. Show the new LLM module structure
tree src/rag_pipeline/llm/ -I __pycache__
```

```
src/rag_pipeline/llm/
├── __init__.py
├── provider.py          <- ABC + OpenAI/Anthropic/Local implementations
├── retry.py             <- Exponential backoff with jitter
├── circuit_breaker.py   <- CLOSED/OPEN/HALF_OPEN state machine
└── fallback.py          <- Orchestrates providers with retry + breakers
```

### Explain the fallback chain

```bash
cat src/rag_pipeline/llm/fallback.py
```

```
Request
  -> Try OpenAI (primary)
    -> Success? Return response
    -> RateLimitError? Retry 3x with backoff
    -> Still failing? Record failure in circuit breaker
  -> Try Anthropic (fallback)
    -> Success? Return response (logged as fallback)
    -> Circuit open? Skip this provider entirely
  -> Try LocalFallback (last resort)
    -> Returns: "Currently unable to process complex queries. Please try again."
    -> Never fails, no external calls
```

### Demonstrate the circuit breaker

```bash
cat src/rag_pipeline/llm/circuit_breaker.py
```

```python
# States:
# CLOSED  -> normal operation, requests pass through
# OPEN    -> provider is down, skip it entirely (fast-fail)
# HALF_OPEN -> after recovery_timeout, try ONE request to test
#             if it succeeds -> back to CLOSED
#             if it fails -> back to OPEN

# Configurable:
# failure_threshold = 5   (5 failures -> OPEN)
# recovery_timeout = 60   (try again after 60 seconds)
```

Without a circuit breaker, if OpenAI is down, every request waits for a timeout. With it, after 5 failures the system skips OpenAI entirely and goes straight to Anthropic. Fast fail.

### Demonstrate retry with backoff

```bash
cat src/rag_pipeline/llm/retry.py
```

```python
# Retry logic:
# Attempt 1: immediate
# Attempt 2: wait 1s + jitter
# Attempt 3: wait 2s + jitter
# Attempt 4: wait 4s + jitter (capped at max_delay)
# Give up -> let fallback chain try next provider
```

Exponential backoff with jitter. The jitter prevents thundering herd - if 1000 clients all retry at the same time, the retries themselves would make things worse.

### Start the Frontend

```bash
# Start the frontend (separate terminal)
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Run the tests (48 new tests!)

```bash
uv run pytest tests/unit/test_provider.py tests/unit/test_retry.py \
  tests/unit/test_circuit_breaker.py tests/unit/test_fallback.py \
  tests/unit/test_generator.py -v
```

### Cleanup

```bash
# Cleanup (before switching branches)
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Resilience Patterns Explained

| Pattern | Problem It Solves | How |
|---------|------------------|-----|
| **Retry + Backoff** | Transient failures (rate limits, timeouts) | Wait and try again, with increasing delays |
| **Circuit Breaker** | Provider outages | Stop calling dead provider, fast-fail to fallback |
| **Fallback Chain** | Total provider failure | Try next provider in priority order |
| **Local Fallback** | All external providers down | Return degraded response, app stays alive |

---

## Summary

LLMs go down. OpenAI has outages, rate limits, and timeouts. An app should not crash when that happens. Retry handles transient errors. Circuit breaker handles outages. Fallback chain provides a Plan B (Anthropic) and Plan C (graceful degradation). The user gets a slightly worse experience instead of an error page.

**Next:** `git checkout 16-production-hardening` - SSE streaming, semantic cache, async queue, prod deploy.
