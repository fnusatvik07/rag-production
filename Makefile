.PHONY: help install dev lint format typecheck security test test-unit test-integration test-e2e test-evals test-all ci clean hooks docker-build docker-up docker-down docker-logs load-test load-test-headless load-test-k6

# Default target
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Setup ─────────────────────────────────────────────────────────────

install: ## Install production dependencies
	uv sync

dev: ## Install all dependencies (including dev tools)
	uv sync --all-extras
	uv run pre-commit install
	@echo "\n✓ Dev environment ready. Run 'make test' to verify."

hooks: ## Install pre-commit hooks
	uv run pre-commit install

# ── Code Quality ──────────────────────────────────────────────────────

lint: ## Run ruff linter
	uv run ruff check src/ tests/

format: ## Auto-format code (black + ruff fix)
	uv run black src/ tests/
	uv run ruff check src/ tests/ --fix

typecheck: ## Run mypy type checker
	uv run mypy src/rag_pipeline/ --ignore-missing-imports

security: ## Run bandit security scanner
	uv run bandit -r src/rag_pipeline/ -c pyproject.toml

# ── Tests ─────────────────────────────────────────────────────────────

test-unit: ## Run unit tests only (fast, no API keys needed)
	uv run pytest tests/unit/ -v

test-integration: ## Run integration tests (needs API keys)
	uv run pytest tests/integration/ -v

test-e2e: ## Run end-to-end tests (needs API keys + Milvus)
	uv run pytest tests/e2e/ -v

test-evals: ## Run RAG evaluation metrics (expensive, LLM judge)
	uv run pytest tests/evals/ -v -s

test: ## Run unit + integration tests
	uv run pytest tests/unit/ tests/integration/ -v

test-all: ## Run all tests including e2e (excludes evals)
	uv run pytest tests/unit/ tests/integration/ tests/e2e/ -v

test-coverage: ## Run tests with coverage report
	uv run pytest tests/unit/ tests/integration/ tests/e2e/ --cov=rag_pipeline --cov-report=term-missing

# ── CI Simulation ─────────────────────────────────────────────────────

ci: format lint typecheck security test ## Simulate full CI pipeline locally
	@echo "\n✓ CI pipeline passed."

# ── Run ───────────────────────────────────────────────────────────────

run: ## Start the API server (port 8000)
	uv run uvicorn rag_pipeline.api:app --host 0.0.0.0 --port 8000 --reload

run-frontend: ## Start the frontend dev server
	cd frontend && npm run dev

# ── Docker ────────────────────────────────────────────────────────────

docker-build: ## Build Docker image
	docker compose build

docker-up: ## Start all services (app + Milvus)
	docker compose up -d

docker-down: ## Stop all services
	docker compose down

docker-logs: ## Tail logs from all services
	docker compose logs -f

# ── Load Testing ─────────────────────────────────────────────────────

load-test: ## Start Locust web UI (http://localhost:8089)
	uv run locust -f tests/load/locustfile.py --host http://localhost:8000

load-test-headless: ## Run Locust headless (10 users, 60s)
	@mkdir -p results
	uv run locust -f tests/load/locustfile.py --host http://localhost:8000 \
		--headless -u 10 -r 2 -t 60s --csv results/load_test \
		--html results/load_test_report.html
	@echo "\n✓ Load test complete. Results in results/"

load-test-k6: ## Run k6 load test (requires k6 installed)
	@mkdir -p results
	k6 run tests/load/k6_load_test.js --env BASE_URL=http://localhost:8000

# ── Cleanup ───────────────────────────────────────────────────────────

clean: ## Remove build artifacts, caches, and temp files
	rm -rf .pytest_cache .mypy_cache .ruff_cache __pycache__ .coverage htmlcov
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✓ Cleaned."
