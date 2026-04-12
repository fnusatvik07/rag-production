# Branch 06: Docker - Containerization

**Previous Branch:** `05-makefile`
**Next Branch:** `07-ci-cd`

---

## What Changed From Branch 05

| File | What Changed |
|------|-------------|
| `Dockerfile` | **NEW** - Multi-stage build: frontend (node:20-alpine) then backend (python:3.11-slim), non-root user, health check |
| `docker-compose.yml` | **NEW** - App service + Milvus standalone with health checks and persistent volumes |
| `.dockerignore` | **NEW** - Excludes tests, docs, dev tools, node_modules from the image |

---

## Setup

```bash
git checkout -- . 2>/dev/null; git clean -fd -- uv.lock 2>/dev/null; git checkout 06-docker
uv sync
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"
```

---

## Try It

### 1. Read the Dockerfile

```bash
cat Dockerfile
```

Two stages: Stage 1 builds the React frontend with Node. Stage 2 installs the Python backend with uv, copies the built frontend in, creates a non-root user, and adds a health check.

### 2. Read docker-compose.yml

```bash
cat docker-compose.yml
```

Two services: `app` (the RAG API built from the Dockerfile) and `milvus` (the vector database). The app waits for Milvus to be healthy before starting. Both have persistent volumes.

### 3. Build the Docker image

```bash
docker compose build
```

This runs both stages of the Dockerfile. First build takes a few minutes - dependency layers are cached after that.

### 4. Start the full stack with docker-compose

```bash
docker compose up -d
```

Starts the app and Milvus in the background. The `-d` flag detaches so you get your terminal back.

### 5. Check that both containers are running

```bash
docker compose ps
```

You should see two services, both with status "Up" or "healthy."

### 6. Verify the app responds

```bash
curl http://localhost:8000/api/health | python3 -m json.tool
```

Returns the health status from inside the container.

### 7. Tail the logs

```bash
docker compose logs -f app
```

Streams logs from the app container. Press Ctrl+C to stop following.

### 8. Check image size

```bash
docker images | grep rag
```

The multi-stage build keeps the image small by excluding Node and frontend source from the final layer.

### 9. Stop everything

```bash
docker compose down
```

Stops and removes the containers. Volumes are preserved for the next run.

### 10. Use Makefile shortcuts

```bash
make docker-build
make docker-up
make docker-down
make docker-logs
```

The Makefile wraps the docker-compose commands.

---

## Frontend

The frontend is built into the Docker image during Stage 1 and served from the container. When running with `docker compose up`, the frontend is available at `http://localhost:8000` - no separate frontend dev server needed.

For local frontend development without Docker:

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

---

## Cleanup

```bash
docker compose down
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## What's Still Missing

See `PRODUCTION_CHECKLIST.md` for the full tracker. Key items not yet configured:

| Category | Status |
|----------|--------|
| CI/CD (GitHub Actions) | Pending - Branch 07 |
| Authentication & Authorization | Pending - Branch 08 |
| Security Guardrails (prompt injection, rate limiting) | Pending - Branch 09 |
| Load Testing | Pending - Branch 10 |

---

## Summary

The app now runs in a container with a multi-stage Dockerfile that builds both frontend and backend into a single image. Docker-compose orchestrates the app alongside Milvus, with health checks ensuring services start in the right order. Next up is automating this with CI/CD.
