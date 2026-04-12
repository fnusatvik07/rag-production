# Branch 04: Pre-commit Hooks

**Environment:** DEV
**Previous Branch:** `03-testing`
**Next Branch:** `05-makefile`

---

## What Changed From Branch 03

| File | What Changed |
|------|-------------|
| `.pre-commit-config.yaml` | **NEW** — 6 hooks: black, ruff, mypy, bandit, detect-secrets, file hygiene |
| `.secrets.baseline` | **NEW** — Known secrets baseline (so detect-secrets doesn't flag existing ones) |
| `pyproject.toml` | Added dev dependencies: black, ruff, mypy, bandit, detect-secrets, pre-commit |
| `uv.lock` | **NEW** — Locked dependency file |
| Various source files | Auto-formatted by black/ruff (spacing, imports, trailing whitespace) |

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
git checkout 04-pre-commit-hooks
uv sync

# 2. See what changed
git diff 03-testing..04-pre-commit-hooks --stat

# 3. Show the pre-commit config
cat .pre-commit-config.yaml
```

### Start the frontend (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Install and run hooks

```bash
# Install hooks (runs automatically on every git commit)
uv run pre-commit install

# Run ALL hooks on all files (demo this in class)
uv run pre-commit run --all-files
```

Students see each hook running:
```
black...............................................................Passed
ruff................................................................Passed
mypy................................................................Passed
bandit..............................................................Passed
Detect secrets......................................................Passed
trim trailing whitespace............................................Passed
fix end of files....................................................Passed
check yaml..........................................................Passed
check for added large files.........................................Passed
```

### Demonstrate each hook failing

```bash
# 1. BLACK — auto-formats code
echo 'x=1;y=2;z=x+y' > /tmp/ugly.py
uv run black /tmp/ugly.py --diff
# Shows: x = 1\ny = 2\nz = x + y

# 2. RUFF — catches lint errors + sorts imports
# Try adding an unused import and committing

# 3. MYPY — catches type errors
echo 'def add(a: int, b: int) -> int: return a + "hello"' > /tmp/bad_types.py
uv run mypy /tmp/bad_types.py
# error: Unsupported operand types for + ("int" and "str")

# 4. BANDIT — catches security issues
echo 'import subprocess; subprocess.call(input())' > /tmp/unsafe.py
uv run bandit /tmp/unsafe.py
# B602: subprocess call with shell=True (security risk)

# 5. DETECT-SECRETS — catches leaked credentials
echo 'API_KEY = "sk-1234567890abcdef"' > /tmp/leaked.py  # pragma: allowlist secret
uv run detect-secrets scan /tmp/leaked.py
# Detects the hardcoded secret
```

### Show what happens on git commit

```bash
# Make a bad change and try to commit
echo "import os, sys, json  # unused imports" >> src/rag_pipeline/config.py
git add src/rag_pipeline/config.py
git commit -m "test bad commit"
# BLOCKED! ruff catches unused imports, black reformats
# The commit is REJECTED until you fix it
git checkout -- src/rag_pipeline/config.py  # undo the bad change
```

> "Pre-commit hooks act as the bouncer at the door. Bad code doesn't get in. Period."

### Cleanup (before switching branches)

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## The 6 Hooks Explained

| Hook | What It Does | Why |
|------|-------------|-----|
| **black** | Auto-formats Python code | Consistent style, no debates about formatting |
| **ruff** | Lints + sorts imports | Catches bugs, removes unused imports, fast (Rust) |
| **mypy** | Static type checking | Catches type errors before runtime |
| **bandit** | Security scanning | Finds common vulnerabilities (SQL injection, shell injection) |
| **detect-secrets** | Scans for leaked credentials | Prevents API keys from being committed |
| **pre-commit-hooks** | Trailing whitespace, YAML check, large files | Basic hygiene |

### Why not just run these in CI?

> "CI catches problems AFTER a push. Pre-commit catches them BEFORE a commit. The feedback loop is 2 seconds vs 5 minutes. Shift left = find bugs early = cheaper to fix."

---

## Teaching Summary

> "Pre-commit hooks automate code quality. Every commit runs black (formatting), ruff (linting), mypy (types), bandit (security), and detect-secrets (credentials). Bad code is physically blocked from entering the repo. This is 'shift left' — catching problems at the earliest possible moment."

**Next:** `git checkout 05-makefile` — One-command setup, test, lint, and CI simulation.
