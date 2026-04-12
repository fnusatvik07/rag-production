# Branch 08: Authentication & Authorization

**Previous Branch:** `07-ci-cd`
**Next Branch:** `09-security-and-guardrails`

---

## What Changed From Branch 07

| File | What Changed |
|------|-------------|
| `src/rag_pipeline/auth.py` | **NEW** - API key auth, JWT tokens, bcrypt password hashing, role-based access control (admin/user/readonly) |
| `src/rag_pipeline/api.py` | Protected endpoints with auth dependencies, added `/auth/token`, `/auth/register`, `/auth/users/me` |
| `src/rag_pipeline/config.py` | Added `jwt_secret`, `jwt_algorithm`, `jwt_expire_minutes`, `api_keys` settings |
| `tests/unit/test_auth.py` | **NEW** - Tests for password hashing, JWT creation/decoding, role checks |
| `tests/integration/test_auth_api.py` | **NEW** - End-to-end auth flow tests via the API |
| `.env.example` | Added `JWT_SECRET`, `API_KEYS` |
| `pyproject.toml` | Added `python-jose`, `bcrypt` dependencies |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 08-auth
uv sync
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

Start the server:

```bash
uv run uvicorn rag_pipeline.api:app --port 8000 --reload
```

---

## Try It

### 1. Call the API without authentication

```bash
curl -s -w "\nHTTP %{http_code}\n" http://localhost:8000/api/v1/documents
```

You get a 401 response: "Authentication required." Before branch 08, this endpoint was open. Now every protected endpoint requires either an API key or a JWT token.

### 2. Call with an API key

```bash
curl -s -w "\nHTTP %{http_code}\n" \
  -H "X-API-Key: dev-key-123" \
  http://localhost:8000/api/v1/documents
```

Returns 200 with the documents list. The `X-API-Key` header authenticates without a login flow - useful for service-to-service calls and scripts.

### 3. Get a JWT token

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}' | python3 -m json.tool
```

Returns an `access_token` with an expiration. Save the token value for the next steps.

### 4. Call with the JWT token

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/documents | python3 -m json.tool
```

The Bearer token works just like the API key but carries user identity and role information.

### 5. Check your identity

```bash
curl -s -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/v1/auth/users/me | python3 -m json.tool
```

Returns the username and role decoded from the token.

### 6. Register a new user with limited role

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"username": "viewer", "password": "viewer123", "role": "readonly"}' | python3 -m json.tool
```

Only admins can register new users. The new user gets the `readonly` role.

### 7. Test role-based access control

```bash
# Get a token for the readonly user
READONLY_TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"username": "viewer", "password": "viewer123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Readonly can list documents
curl -s -w "\nHTTP %{http_code}\n" \
  -H "Authorization: Bearer $READONLY_TOKEN" \
  http://localhost:8000/api/v1/documents

# Readonly CANNOT upload (requires user or admin role)
curl -s -w "\nHTTP %{http_code}\n" \
  -H "Authorization: Bearer $READONLY_TOKEN" \
  -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@tests/fixtures/test.pdf"
# 403 Forbidden - Insufficient permissions
```

### 8. Try an invalid token

```bash
curl -s -w "\nHTTP %{http_code}\n" \
  -H "Authorization: Bearer invalid-token-here" \
  http://localhost:8000/api/v1/documents
# 401 - Invalid token
```

### 9. Run the auth tests

```bash
uv run pytest tests/unit/test_auth.py -v
uv run pytest tests/integration/test_auth_api.py -v
```

### 10. Health endpoint stays public

```bash
curl -s http://localhost:8000/api/health | python3 -m json.tool
```

The health check endpoint has no auth requirement - load balancers and monitoring tools need unauthenticated access to it.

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
| Security Guardrails (prompt injection, rate limiting) | Pending - Branch 09 |
| Load Testing | Pending - Branch 10 |
| Observability (Prometheus metrics) | Pending - Branch 11 |
| Monitoring & Tracing (LangSmith) | Pending - Branch 12 |

---

## Summary

The API is now protected with two auth modes - API keys for service-to-service calls and JWT tokens for user-facing flows. Role-based access control enforces three permission levels (admin, user, readonly) so different callers get different capabilities. Next up is adding security guardrails for prompt injection, PII detection, and rate limiting.
