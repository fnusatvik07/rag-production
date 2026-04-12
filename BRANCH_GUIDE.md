# Branch 07: CI/CD

**Environment:** QA
**Previous Branch:** `06-docker`
**Next Branch:** `08-auth`

---

## What Changed From Branch 06

| File | What Changed |
|------|-------------|
| `.github/workflows/ci.yml` | **NEW** — Main CI pipeline: lint -> typecheck -> security -> test -> docker build |
| `.github/workflows/evals.yml` | **NEW** — Separate RAG evaluation workflow (manual trigger, expensive) |

---

## Commands to Run

```bash
# 1. Switch to this branch
git checkout 07-ci-cd
uv sync

# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 2. See the CI workflow
cat .github/workflows/ci.yml

# 3. See the evals workflow
cat .github/workflows/evals.yml
```

### Show the CI pipeline stages

```bash
# The CI pipeline has these jobs (in order):
# 1. quality    — black, ruff, mypy, bandit (parallel)
# 2. test       — unit + integration tests with coverage
# 3. docker     — build Docker image + Trivy security scan
```

> "Notice the pipeline mirrors what `make ci` does locally. Same checks, same order. If it passes locally, it passes in CI."

### Simulate CI locally

```bash
make ci
# Runs: format -> lint -> typecheck -> security -> test
# This is the same sequence as the GitHub Actions pipeline

# Build Docker (same as CI docker job)
docker build -t documind .
```

### Start the Frontend

```bash
# Start the frontend (separate terminal)
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Show the evals workflow (separate)

```bash
cat .github/workflows/evals.yml
```

> "RAG evals are expensive ($0.50+ per run) and slow. They run on a separate manual trigger, not on every push. Run evals when changing the prompt, the retrieval logic, or the chunking strategy."

### Key CI concepts to teach

```bash
# Show the workflow triggers
grep -A5 "^on:" .github/workflows/ci.yml
# Runs on: push to main, all pull requests

# Show caching (speeds up CI by 60%)
grep -A5 "cache" .github/workflows/ci.yml
# Caches uv dependencies between runs

# Show the Trivy scan (container vulnerability detection)
grep -A5 "trivy" .github/workflows/ci.yml
# Scans the Docker image for CVEs
```

### Cleanup

```bash
# Cleanup (before switching branches)
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Teaching Summary

> "CI automates the gatekeeping. No human should have to remember to run linters, tests, and security scans. Push the code, CI runs everything, and blocks the merge if anything fails. Evals run separately because they're expensive — they are not needed on every commit."

**Next:** `git checkout 08-auth` — JWT authentication, API keys, and role-based access.
