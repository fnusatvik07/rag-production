# Branch 03: Testing

**Previous Branch:** `02-logging-and-error-handling`
**Next Branch:** `04-pre-commit-hooks`

---

## What Changed From Branch 02

| File | What Changed |
|------|-------------|
| `tests/conftest.py` | **NEW** - Shared fixtures: settings, pipeline, sample files, async client |
| `tests/unit/test_config.py` | **NEW** - Settings validation, Environment enum, validate_basic() |
| `tests/unit/test_exceptions.py` | **NEW** - Exception hierarchy, catchability via base class |
| `tests/unit/test_models.py` | **NEW** - Chunk, RetrievedChunk, Answer, HealthStatus data models |
| `tests/unit/test_chunker.py` | **NEW** - Token-based chunking, overlap, determinism, edge cases |
| `tests/unit/test_document_loader.py` | **NEW** - File loading, path handling, doc_id stability |
| `tests/integration/test_api.py` | **NEW** - All API endpoints, versioning, request IDs, error handling |
| `tests/e2e/test_pipeline.py` | **NEW** - Full ingest-ask-verify pipeline flows |
| `tests/evals/test_rag_evals.py` | **NEW** - DeepEval RAG quality metrics (faithfulness, relevancy, etc.) |
| `pyproject.toml` | Added test dependencies: pytest, pytest-cov, pytest-asyncio, httpx, deepeval |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 03-testing
uv sync

# Make sure .env has your API keys for integration/e2e tests
# Unit tests do not need API keys
```

---

## Try It

### 1. Run unit tests (fast, no API keys needed)

```bash
uv run pytest tests/unit/ -v
```

You should see around 30 tests passing. These cover config validation, exception hierarchy, data models, token chunking, and document loading. They run in under a second with no external calls.

### 2. Run a single test file

```bash
uv run pytest tests/unit/test_chunker.py -v
```

This runs just the chunker tests. Look at the test names - they verify token counts, overlap behavior, deterministic doc IDs, and edge cases like empty input.

### 3. Run integration tests (needs API keys in .env)

```bash
uv run pytest tests/integration/test_api.py -v
```

These hit the real API via FastAPI's TestClient. They verify:
- Health endpoint returns `{"ok": true/false}`
- `/api/v1/documents` returns a list
- `/api/v1/chat` accepts a question and returns an answer with sources
- Old `/api/documents` paths return 404 (versioning works)
- Every response has an `X-Request-ID` header
- Error responses use correct HTTP status codes

### 4. Run e2e tests (needs API keys + Milvus connection)

```bash
uv run pytest tests/e2e/ -v
```

These test the full pipeline: ingest a document, ask a question, verify the answer references the ingested content. They use real OpenAI embeddings and Milvus storage.

### 5. Run the RAG evaluation suite (expensive - uses LLM-as-judge)

```bash
uv run pytest tests/evals/ -v -s
```

This runs DeepEval metrics against a golden test set:
- **Faithfulness** - does the answer stick to the retrieved context (no hallucinations)?
- **Answer Relevancy** - does the answer address the question?
- **Contextual Relevancy** - did retrieval return relevant chunks?
- **Contextual Precision** - are the most relevant chunks ranked first?
- **Contextual Recall** - did retrieval find all relevant chunks?
- **GEval Correctness** - overall answer quality scored by an LLM judge

The `-s` flag shows print output so you can see individual metric scores.

### 6. Run all tests except evals

```bash
uv run pytest tests/ --ignore=tests/evals -v
```

This is the typical pre-commit run - unit + integration + e2e but skipping the expensive eval suite.

### 7. Run tests with coverage

```bash
uv run pytest tests/unit/ tests/integration/ --cov=rag_pipeline --cov-report=term-missing
```

This shows which lines in the source code are covered by tests and which are not.

---

## Cleanup

No server to stop - tests use FastAPI's TestClient (in-process, no port needed).

---

## Key Takeaways

- **Unit tests** are fast (< 1s) and need no API keys - run them constantly during development
- **Integration tests** verify the HTTP layer with real backends - run before pushing
- **E2E tests** cover the full ingest-ask pipeline - run to validate the whole system
- **RAG evals** use LLM-as-judge to measure answer quality beyond pass/fail - run on demand or weekly
- Test folders are separated so you can run exactly the scope you need

**Next:** `git checkout 04-pre-commit-hooks` - code formatting, linting, type checking, and security scanning.
