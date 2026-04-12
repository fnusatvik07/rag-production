# Branch 10: Load Testing + QA Deployment (GCP)

**Environment:** QA
**Previous Branch:** `09-security-and-guardrails`
**Next Branch:** `11-observability`
**DEPLOY CHECKPOINT: Deploy QA to GCP Cloud Run**

---

## What Changed From Branch 09

| File | What Changed |
|------|-------------|
| `tests/load/locustfile.py` | **NEW** — Locust load test scenarios (Python-based) |
| `tests/load/k6_load_test.js` | **NEW** — k6 load test with SLA thresholds (JavaScript-based) |
| `Makefile` | Added `load-test`, `load-test-k6` targets |
| `infra/gcp/main.tf` | **NEW** — Terraform for GCP Cloud Run + Artifact Registry + Secret Manager |
| `infra/gcp/deploy.sh` | **NEW** — Quick 6-step GCP CLI deploy script |
| `infra/gcp/teardown.sh` | **NEW** — Cloud Run + registry + secrets cleanup |
| `pyproject.toml` | Added `locust` dependency |

---

## Commands to Run

```bash
# 1. Switch to this branch
git checkout 10-load-testing
uv sync

# Kill any existing processes on the ports
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Port 8000 cleared"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Port 5173 cleared"

# 2. See what changed
git diff 09-security-and-guardrails..10-load-testing --stat
```

### Start the frontend (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### Run Locust load tests (Python-based, web UI)

```bash
# Start the app first
uv run uvicorn rag_pipeline.api:app --port 8000 &

# Run Locust with web UI
uv run locust -f tests/load/locustfile.py --host http://localhost:8000
# Open http://localhost:8089 in browser
# Set: 10 users, 2 spawn rate, then click "Start swarming"

# Or run headless (CI-friendly)
uv run locust -f tests/load/locustfile.py \
  --host http://localhost:8000 \
  --headless -u 10 -r 2 -t 30s
```

### Show the load test scenarios

```bash
cat tests/load/locustfile.py
```

> "Locust simulates real user behavior: browse documents, upload files, ask questions. Each 'user' has wait times between actions, just like real users."

### Run k6 load tests (JavaScript-based, SLA thresholds)

```bash
# Install k6 first
brew install k6

# Run with thresholds
k6 run tests/load/k6_load_test.js
```

```bash
cat tests/load/k6_load_test.js
```

> "k6 lets you set SLA thresholds: 'p95 latency must be under 500ms, error rate under 1%.' If the test fails the threshold, CI fails. This is how you catch performance regressions."

### Locust vs k6

| Feature | Locust (Python) | k6 (JavaScript) |
|---------|----------------|-----------------|
| Language | Python | JavaScript |
| Web UI | Built-in dashboard | CLI + Grafana |
| Thresholds | Manual | Built-in SLA checks |
| Best for | Exploratory testing | CI/CD gates |

### Cleanup (before switching branches)

```bash
lsof -ti:8000 | xargs kill -9 2>/dev/null; echo "Backend stopped"
lsof -ti:5173 | xargs kill -9 2>/dev/null; echo "Frontend stopped"
```

---

## DEPLOY QA TO GCP

The QA branches (06-10) are complete. Time to deploy to GCP Cloud Run.

### Prerequisites

```bash
# Install Google Cloud SDK
brew install google-cloud-sdk

# Login
gcloud auth login

# Create/select a project
gcloud projects create documind-qa --name="DocuMind QA" 2>/dev/null
gcloud config set project documind-qa
# Or use existing: gcloud config set project THE_PROJECT_ID

# Enable billing (required for Cloud Run)
# Go to https://console.cloud.google.com/billing

# Set env vars
export GCP_PROJECT_ID="$(gcloud config get-value project)"
export OPENAI_API_KEY="your-key-here"  # pragma: allowlist secret
export MILVUS_URI="https://your-cluster.zilliz.com"
export MILVUS_TOKEN="your-token-here"
```

### Deploy with the script

```bash
chmod +x infra/gcp/deploy.sh
./infra/gcp/deploy.sh
```

This runs 6 steps:
1. Enables GCP APIs (Cloud Run, Artifact Registry, Cloud Build, Secret Manager)
2. Creates Artifact Registry repository
3. Builds container with Cloud Build (no local Docker needed)
4. Creates secrets in Secret Manager
5. Deploys to Cloud Run
6. Gets the service URL

Output:
```
============================================
  Deployment Complete!
============================================
  Service URL:  https://documind-qa-abc123-uc.a.run.app
  Health:       https://documind-qa-abc123-uc.a.run.app/api/health
============================================
```

### Verify and run load tests against cloud

```bash
# Health check
curl https://documind-qa-abc123-uc.a.run.app/api/health

# Run load tests against the cloud deployment
uv run locust -f tests/load/locustfile.py \
  --host https://documind-qa-abc123-uc.a.run.app \
  --headless -u 10 -r 2 -t 60s
```

### Cleanup

```bash
./infra/gcp/teardown.sh
```

---

## Teaching Summary

> "Load testing tells you your limits BEFORE users find them. Locust for exploratory testing with a nice UI, k6 for CI/CD with hard SLA thresholds. And now our QA environment is live on GCP Cloud Run — serverless, scales to zero when idle, costs nothing when no one's testing."

**Next:** `git checkout 11-observability` — Prometheus metrics, LLM cost tracking, prompt versioning.
