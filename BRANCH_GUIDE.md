# Branch 08: Authentication & Authorization

**Environment:** QA
**Previous Branch:** `07-ci-cd`
**Next Branch:** `09-security-and-guardrails`

---

## What Changed From Branch 07

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/auth.py` | **NEW** — JWT tokens, API key validation, role-based access (admin/user) |
| `src/rag_pipeline/api.py` | Added auth dependencies to protected endpoints |
| `src/rag_pipeline/config.py` | Added `auth_enabled`, `jwt_secret`, `api_keys` settings |
| `tests/unit/test_auth.py` | **NEW** — Auth module unit tests |
| `tests/integration/test_auth_api.py` | **NEW** — API auth integration tests |
| `.env.example` | Added JWT_SECRET, API_KEYS, AUTH_ENABLED |
| `pyproject.toml` | Added `pyjwt` dependency |

---

## Commands to Run

```bash
# 1. Switch to this branch
git checkout 08-auth
uv sync

# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 2. See what changed
git diff 07-ci-cd..08-auth --stat

# 3. Show the auth module
cat src/rag_pipeline/auth.py
```

### Demonstrate unprotected vs protected API

```bash
# Start with auth DISABLED (like branches 00-07)
AUTH_ENABLED=false uv run uvicorn rag_pipeline.api:app --port 8000 --reload

# Everything works without tokens:
curl http://localhost:8000/api/v1/documents
# 200 OK

# Now start with auth ENABLED:
AUTH_ENABLED=true JWT_SECRET=my-dev-key uv run uvicorn rag_pipeline.api:app --port 8000 --reload  # pragma: allowlist secret

# Same endpoint now requires auth:
curl http://localhost:8000/api/v1/documents
# 401 Unauthorized — "Not authenticated"

# Use an API key:
curl -H "X-API-Key: test-api-key" http://localhost:8000/api/v1/documents
# 200 OK
```

### Show JWT token flow

```bash
# 1. Login to get a JWT token
curl -X POST http://localhost:8000/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin"}'  # pragma: allowlist secret
# Returns: {"access_token": "eyJ...", "token_type": "bearer"}

# 2. Use the token
curl -H "Authorization: Bearer eyJ..." http://localhost:8000/api/v1/documents
# 200 OK

# 3. Show what is INSIDE the token (decode at jwt.io)
# payload: {"sub": "admin", "role": "admin", "exp": 1234567890}
```

### Show role-based access

```bash
# Admin can do everything
# Regular user cannot delete documents or access admin endpoints

# Show the role check in code:
grep -n "role\|admin\|require_role" src/rag_pipeline/auth.py
```

### Start the Frontend

```bash
# Start the frontend (separate terminal)
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Run the auth tests

```bash
uv run pytest tests/unit/test_auth.py -v
uv run pytest tests/integration/test_auth_api.py -v
```

### Cleanup

```bash
# Cleanup (before switching branches)
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Auth Architecture

```
Request → API Key check → OK (stateless, simple)
          ↓ (no API key)
        JWT Bearer token → Decode → Check role → OK
          ↓ (no token)
        401 Unauthorized
```

| Method | When to Use | Pros | Cons |
|--------|------------|------|------|
| **API Key** | Service-to-service, scripts | Simple, stateless | No expiry, no roles |
| **JWT Token** | User-facing, browser apps | Expiry, roles, stateless | Need to handle refresh |

---

## Teaching Summary

> "Never ship an unprotected API. API keys for service-to-service calls, JWT tokens for user sessions. Role-based access controls who can do what. And notice: auth is toggled by config (`AUTH_ENABLED`), so dev can still be easy while prod is locked down."

**Next:** `git checkout 09-security-and-guardrails` — Prompt injection protection, PII detection, rate limiting.
