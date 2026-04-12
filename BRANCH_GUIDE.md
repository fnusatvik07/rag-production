# Branch 03: Testing

**Environment:** DEV
**Previous Branch:** `02-logging-and-error-handling`
**Next Branch:** `04-pre-commit-hooks`

---

## What Changed From Branch 02

| File | What Changed |
|------|-------------|
| `tests/conftest.py` | **NEW** — Shared fixtures (FastAPI test client, mock pipeline, temp files) |
| `tests/unit/test_config.py` | **NEW** — Settings validation, env parsing, defaults |
| `tests/unit/test_chunker.py` | **NEW** — Token chunking logic, overlap, edge cases |
| `tests/unit/test_document_loader.py` | **NEW** — PDF/TXT/MD loading |
| `tests/unit/test_exceptions.py` | **NEW** — Exception hierarchy verification |
| `tests/unit/test_models.py` | **NEW** — Pydantic model serialization |
| `tests/integration/test_api.py` | **NEW** — API endpoint tests with real HTTP calls |
| `tests/e2e/test_pipeline.py` | **NEW** — Full pipeline test (needs API keys) |
| `tests/evals/test_rag_evals.py` | **NEW** — RAG quality evaluation with DeepEval (LLM judge) |
| `pyproject.toml` | Added test dependencies: pytest, pytest-cov, httpx, deepeval |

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
git checkout 03-testing
uv sync --all-extras

# 2. See what changed
git diff 02-logging-and-error-handling..03-testing --stat

# 3. Show the test structure
tree tests/ -I __pycache__
```

```
tests/
├── conftest.py              ← Shared fixtures
├── unit/                    ← Fast, no API keys needed
│   ├── test_config.py
│   ├── test_chunker.py
│   ├── test_document_loader.py
│   ├── test_exceptions.py
│   └── test_models.py
├── integration/             ← Needs API keys
│   └── test_api.py
├── e2e/                     ← Full pipeline, needs API keys + Milvus
│   └── test_pipeline.py
└── evals/                   ← RAG quality metrics, expensive (LLM judge)
    └── test_rag_evals.py
```

### Start the frontend (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Run the tests

```bash
# Unit tests — fast, no API keys needed (demo these first)
uv run pytest tests/unit/ -v
# 32 passed in 0.09s

# Integration tests — needs OPENAI_API_KEY
uv run pytest tests/integration/ -v

# E2E tests — needs OPENAI_API_KEY + MILVUS_URI + MILVUS_TOKEN
uv run pytest tests/e2e/ -v

# RAG evaluations — expensive, uses LLM as judge
uv run pytest tests/evals/ -v -s

# All together with coverage
uv run pytest tests/unit/ tests/integration/ --cov=rag_pipeline --cov-report=term-missing
```

### Show the test pyramid

```bash
# Count tests at each level
echo "Unit:        $(uv run pytest tests/unit/ -q --tb=no 2>&1 | tail -1)"
echo "Integration: $(uv run pytest tests/integration/ -q --tb=no 2>&1 | tail -1)"
echo "E2E:         $(uv run pytest tests/e2e/ -q --tb=no 2>&1 | tail -1)"
```

> "Unit tests are fast and free — run them on every save. Integration tests need API keys. E2E tests are slow and expensive. This is the test pyramid: many unit, fewer integration, even fewer e2e."

### Show the shared fixtures

```bash
cat tests/conftest.py
```

Key things to point out:

```python
@pytest.fixture
def client():
    """FastAPI test client — no real server needed."""
    return TestClient(app)

@pytest.fixture
def mock_pipeline(monkeypatch):
    """Mock the pipeline so tests don't need real API keys."""
    # Integration tests use REAL APIs
    # Unit tests use mocks — fast, free, deterministic
```

### Show a unit test

```bash
cat tests/unit/test_config.py
```

> "This tests that Settings reads environment variables correctly, that defaults work, that validation catches errors. If anyone changes config.py, these tests catch breakage instantly."

### Show RAG evaluations (unique to LLM apps)

```bash
cat tests/evals/test_rag_evals.py
```

> "Regular apps just test input → output. RAG apps need to evaluate QUALITY: Is the answer relevant? Does it use the context? Is it faithful to the sources? DeepEval with an LLM judge scores these."

### Cleanup (before switching branches)

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Test Categories Explained

| Type | Speed | Cost | What It Tests | API Keys? |
|------|-------|------|---------------|-----------|
| **Unit** | ~0.1s | Free | Individual functions in isolation | No |
| **Integration** | ~2s | ~$0.01 | API endpoints with real HTTP | Yes |
| **E2E** | ~10s | ~$0.05 | Full ingest → query pipeline | Yes + Milvus |
| **Evals** | ~30s | ~$0.50 | RAG answer quality (LLM judge) | Yes |

---

## What This Branch Fixed

| Before (Branches 00-02) | After (Branch 03) |
|---|---|
| Zero tests | 32 unit + integration + e2e + eval tests |
| "Push and pray" | Run tests before every deploy |
| No way to catch regressions | Failing test = blocked merge |
| No quality measurement | DeepEval scores answer relevancy, faithfulness |

---

## Teaching Summary

> "Tests are the safety net. Unit tests are fast and free — run them constantly. Integration tests verify the real API. E2E tests verify the full pipeline. And for RAG apps, there is a special category: evaluations that measure answer QUALITY, not just correctness."

**Next:** `git checkout 04-pre-commit-hooks` — Automates code quality with black, ruff, mypy, bandit, and detect-secrets.
