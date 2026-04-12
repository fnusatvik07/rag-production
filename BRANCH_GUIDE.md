# Branch 07: CI/CD - GitHub Actions

**Previous Branch:** `06-docker`
**Next Branch:** `08-auth`

---

## What Changed From Branch 06

| File | What Changed |
|------|-------------|
| `.github/workflows/ci.yml` | **NEW** - CI pipeline with 4 jobs: quality checks, unit tests, integration tests, Docker build |
| `.github/workflows/evals.yml` | **NEW** - Separate workflow for RAG evaluations (manual trigger + weekly schedule) |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 07-ci-cd
uv sync
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

---

## Try It

### 1. Read the CI workflow

```bash
cat .github/workflows/ci.yml
```

Four jobs run in order:

- **quality** - black format check, ruff lint, mypy type check, bandit security scan
- **test-unit** - runs after quality passes, no API keys needed
- **test-integration** - runs after quality passes (parallel with unit), needs secrets
- **docker** - runs after both test jobs pass, builds the Docker image with GitHub Actions cache

### 2. Read the evals workflow

```bash
cat .github/workflows/evals.yml
```

This is a separate workflow because RAG evaluations are expensive (they call an LLM judge). It runs on manual trigger or weekly schedule, not on every push.

### 3. Simulate CI locally with the Makefile

```bash
make ci
```

This runs the same checks as the CI pipeline: format, lint, typecheck, security, test. If `make ci` passes locally, the GitHub Actions pipeline will pass too.

### 4. Run just the quality checks

```bash
make format
make lint
make typecheck
make security
```

Each of these matches a step in the `quality` job of the CI pipeline.

### 5. Run unit tests (same as CI)

```bash
make test-unit
```

Unit tests run without API keys - they use mocks and fixtures.

### 6. Run integration tests (same as CI)

```bash
make test
```

Integration tests need `OPENAI_API_KEY`, `MILVUS_URI`, and `MILVUS_TOKEN` in your `.env` file.

### 7. Build the Docker image (same as CI)

```bash
docker compose build
```

The CI pipeline builds the image but does not push it. That happens in the deploy workflow (Branch 14+).

### 8. Check CI would pass on a push

```bash
make ci && docker compose build && echo "CI would pass"
```

If this succeeds, a push to main would pass all checks.

### 9. See how concurrency works

Look at the `concurrency` block in `ci.yml`:

```bash
head -8 .github/workflows/ci.yml
```

The `cancel-in-progress: true` setting means pushing again while CI is running cancels the old run. No wasted compute on stale commits.

### 10. Trigger CI (if you push to GitHub)

```bash
git push origin 07-ci-cd
```

Go to the repo's Actions tab to watch the pipeline run. Each job shows green/red status and logs.

---

## Frontend

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

---

## Cleanup

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## What's Still Missing

See `PRODUCTION_CHECKLIST.md` for the full tracker. Key items not yet configured:

| Category | Status |
|----------|--------|
| Authentication & Authorization | Pending - Branch 08 |
| Security Guardrails (prompt injection, rate limiting) | Pending - Branch 09 |
| Load Testing | Pending - Branch 10 |
| Observability (Prometheus metrics) | Pending - Branch 11 |

---

## Summary

The CI pipeline automates the quality checks, tests, and Docker build on every push and pull request. RAG evaluations run separately on a manual or weekly schedule to avoid burning LLM credits on every commit. Running `make ci` locally mirrors the pipeline so issues are caught before pushing.
