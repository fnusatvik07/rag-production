# Branch 04: Pre-commit Hooks

**Previous Branch:** `03-testing`
**Next Branch:** `05-makefile`

---

## What Changed From Branch 03

| File | What Changed |
|------|-------------|
| `.pre-commit-config.yaml` | **NEW** - 6 hooks: black, ruff, mypy, bandit, detect-secrets, file hygiene |
| `.secrets.baseline` | **NEW** - Known secrets baseline for detect-secrets |
| `pyproject.toml` | Added dev dependencies: black, ruff, mypy, bandit, detect-secrets, pre-commit |
| Various source files | Auto-formatted by black/ruff, type annotations fixed for mypy, nosec comments for bandit |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 04-pre-commit-hooks
uv sync

# Install the git hooks
uv run pre-commit install
```

---

## Try It

### 1. Run all hooks on the entire codebase

```bash
uv run pre-commit run --all-files
```

You should see each hook passing:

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

### 2. Break formatting and watch black fix it

```bash
# Create a badly formatted file
echo 'x=1;y=2;z=x+y' > /tmp/ugly.py

# See what black would change (dry run)
uv run black /tmp/ugly.py --diff
# Output shows: x = 1 / y = 2 / z = x + y (reformatted)

# Actually fix it
uv run black /tmp/ugly.py
cat /tmp/ugly.py
# Now properly formatted with one statement per line
```

### 3. Catch a type error with mypy

```bash
echo 'def add(a: int, b: int) -> int: return a + "hello"' > /tmp/bad_types.py
uv run mypy /tmp/bad_types.py
# error: Unsupported operand types for + ("int" and "str")
```

### 4. Catch a security issue with bandit

```bash
echo 'import subprocess; subprocess.call(input())' > /tmp/unsafe.py
uv run bandit /tmp/unsafe.py
# B602: subprocess call with shell=True identified as a security risk
```

### 5. Catch a leaked secret with detect-secrets

```bash
echo 'API_KEY = "AKIAIOSFODNN7EXAMPLE"' > /tmp/leaked.py  # pragma: allowlist secret
uv run detect-secrets scan /tmp/leaked.py
# Detects the hardcoded AWS key pattern
```

### 6. Run ruff to catch lint errors

```bash
uv run ruff check src/ tests/
# Should pass clean. To see what ruff catches, try:

echo 'import os, sys, json' > /tmp/unused.py
uv run ruff check /tmp/unused.py
# F401: os, sys, json imported but unused
```

### 7. Try to commit bad code (hooks block it)

```bash
echo "import os, sys, json  # unused imports" >> src/rag_pipeline/config.py
git add src/rag_pipeline/config.py
git commit -m "test bad commit"
# BLOCKED - ruff catches unused imports, black reformats
# The commit is rejected until you fix the issues

# Undo the bad change
git checkout -- src/rag_pipeline/config.py
```

### 8. Run individual tools directly

```bash
# Format all code
uv run black src/ tests/

# Lint with auto-fix
uv run ruff check src/ tests/ --fix

# Type check
uv run mypy src/rag_pipeline/ --ignore-missing-imports

# Security scan
uv run bandit -r src/rag_pipeline/ -c pyproject.toml
```

---

## Cleanup

```bash
rm -f /tmp/ugly.py /tmp/bad_types.py /tmp/unsafe.py /tmp/leaked.py
```

---

## Key Takeaways

- **black** auto-formats code to a consistent style - no formatting debates in code review
- **ruff** catches real bugs (unused imports, unreachable code) and is 10-100x faster than flake8
- **mypy** finds type errors before runtime - wrong argument types, missing returns, None-safety
- **bandit** catches security vulnerabilities - hardcoded passwords, shell injection, weak hashes
- **detect-secrets** prevents API keys from entering the repo
- Pre-commit hooks run on every `git commit` - bad code is blocked before it enters the repo

**Next:** `git checkout 05-makefile` - one-command workflows for setup, testing, and CI simulation.
