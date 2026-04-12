# Branch 05: Makefile - One-Command Workflows

**Previous Branch:** `04-pre-commit-hooks`
**Next Branch:** `06-docker`

---

## What Changed From Branch 04

| File | What Changed |
|------|-------------|
| `Makefile` | **NEW** - Targets for dev setup, linting, formatting, type checking, security scanning, testing, and CI simulation |
| `infra/azure/main.tf` | **NEW** - Azure Terraform config (DEV environment) |
| `infra/azure/deploy.sh` | **NEW** - Azure deploy script |
| `infra/azure/teardown.sh` | **NEW** - Azure teardown script |
| `infra/azure/env/dev.tfvars` | **NEW** - Azure DEV environment variables |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 05-makefile
uv sync
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

---

## Try It

### 1. See all available Makefile targets

```bash
make help
```

This prints every target with a short description. Each line is a one-command workflow.

### 2. Set up the dev environment

```bash
make dev
```

This runs `uv sync --all-extras` and installs pre-commit hooks. You should see a success message at the end.

### 3. Run the linter

```bash
make lint
```

Runs `ruff check` across `src/` and `tests/`. If everything passes, there is no output. If there are issues, ruff prints them with file paths and line numbers.

### 4. Auto-format the code

```bash
make format
```

Runs `black` for formatting and `ruff check --fix` for auto-fixable lint issues. Changed files are printed to the terminal.

### 5. Run the type checker

```bash
make typecheck
```

Runs `mypy` on `src/rag_pipeline/`. Reports type errors if any exist.

### 6. Run the security scanner

```bash
make security
```

Runs `bandit` against the source code. Reports potential security issues with severity ratings.

### 7. Run the tests

```bash
make test
```

Runs unit and integration tests via pytest. You see pass/fail counts and any failures.

### 8. Simulate the full CI pipeline locally

```bash
make ci
```

This runs format, lint, typecheck, security, and test - in that order. If all steps pass, you see "CI pipeline passed." If any step fails, the pipeline stops at that step.

### 9. Start the API server

```bash
make run
```

Starts uvicorn on port 8000 with hot reload. Hit `http://localhost:8000/api/health` to verify.

### 10. Clean up build artifacts

```bash
make clean
```

Removes `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `__pycache__`, and coverage files.

---

## Frontend

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

Or use the Makefile target:

```bash
make run-frontend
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
| Containerization (Dockerfile, docker-compose) | Pending - Branch 06 |
| CI/CD (GitHub Actions) | Pending - Branch 07 |
| Authentication & Authorization | Pending - Branch 08 |
| Security Guardrails (prompt injection, rate limiting) | Pending - Branch 09 |

---

## Summary

The Makefile wraps every workflow - dev setup, code quality, testing, CI simulation - into single commands. Running `make ci` locally catches the same issues that a CI server would, before you push. Next up is containerizing the app with Docker.
