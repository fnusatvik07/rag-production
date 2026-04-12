# Branch 06: Docker

**Environment:** QA
**Previous Branch:** `05-makefile`
**Next Branch:** `07-ci-cd`

---

## What Changed From Branch 05

| File | What Changed |
|------|-------------|
| `Dockerfile` | **NEW** — Multi-stage build: Node frontend + Python backend |
| `docker-compose.yml` | **NEW** — App + Milvus (standalone) for local dev |
| `.dockerignore` | **NEW** — Excludes .env, .git, node_modules, __pycache__ |
| `Makefile` | Added `docker-build`, `docker-run`, `docker-up`, `docker-down` targets |

---

## Commands to Run

```bash
# 1. Switch to this branch
git checkout 06-docker
uv sync

# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 2. See what changed
git diff 05-makefile..06-docker --stat

# 3. Show the Dockerfile
cat Dockerfile
```

### Explain the multi-stage build

```dockerfile
# Stage 1: Build the React frontend
FROM node:20-alpine AS frontend-build
COPY frontend/ ./
RUN npm ci && npm run build
# Output: /app/frontend/dist (static files)

# Stage 2: Python backend + frontend static files
FROM python:3.11-slim AS backend
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev --frozen          # install deps (cached layer)
COPY src/ ./src/
COPY --from=frontend-build /app/frontend/dist ./frontend/dist  # copy built frontend
USER appuser                            # non-root for security
CMD ["uv", "run", "uvicorn", "rag_pipeline.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

> "Two stages: first build the React frontend, then copy the result into the Python image. Final image has no Node.js, no source code — just the compiled output. Smaller, faster, more secure."

### Build and run

```bash
# Build the Docker image
docker build -t documind .

# Run it
docker run -p 8000:8000 --env-file .env documind

# Or use docker-compose (app + Milvus)
docker compose up -d
docker compose logs -f app

# Verify
curl http://localhost:8000/api/health | python -m json.tool

# Stop
docker compose down
```

### Start the Frontend

```bash
# Start the frontend (separate terminal)
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Show the .dockerignore

```bash
cat .dockerignore
```

> "Never put `.env`, `.git`, or `node_modules` in a Docker image. `.dockerignore` is like `.gitignore` for Docker builds."

### Key Docker concepts to teach

```bash
# Show layer caching — deps do not reinstall if only code changes
docker build -t documind .   # first build: slow (installs everything)
# Edit a Python file
docker build -t documind .   # second build: fast (deps cached, only code layer rebuilds)

# Show image size
docker images | grep documind
# ~250MB (Python slim + deps + frontend)

# Show non-root user
docker run documind whoami
# appuser (not root — security best practice)
```

### Cleanup

```bash
# Cleanup (before switching branches)
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## Teaching Summary

> "Docker = reproducible builds. Same image runs on your laptop, in CI, in staging, in production. No more 'works on my machine.' The multi-stage build keeps the image small, and the non-root user prevents container escape attacks."

**Next:** `git checkout 07-ci-cd` — GitHub Actions CI pipeline.
