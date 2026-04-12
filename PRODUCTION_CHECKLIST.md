# Production Readiness Checklist

Track what has been configured and what is still pending as the app progresses toward production.

---

## Config & Environment
- [x] Validated config with type safety - pydantic-settings *(Branch 01)*
- [x] Environment enum (dev/qa/staging/prod) *(Branch 01)*
- [x] Custom exception hierarchy *(Branch 01)*
- [x] API versioning (/api/v1/) *(Branch 01)*

## Logging & Error Handling
- [x] Structured JSON logging *(Branch 02)*
- [x] Request ID tracing *(Branch 02)*
- [x] Global error handlers with proper HTTP status codes *(Branch 02)*

## Testing
- [x] Unit tests *(Branch 03)*
- [x] Integration tests *(Branch 03)*
- [x] Security tests *(Branch 03)*
- [x] RAG evaluation suite (golden set + LLM judge) *(Branch 03)*

## Code Quality
- [x] Code formatting - black *(Branch 04)*
- [x] Linting + import sorting - ruff *(Branch 04)*
- [x] Type checking - mypy *(Branch 04)*
- [x] Security scanning - bandit *(Branch 04)*
- [x] Secret detection - detect-secrets *(Branch 04)*

## Build & Automation
- [ ] Makefile for one-command workflows *(Branch 05)*
- [ ] `make dev` / `make test` / `make ci` *(Branch 05)*

## Containerization
- [ ] Multi-stage Dockerfile *(Branch 06)*
- [ ] docker-compose for local dev *(Branch 06)*
- [ ] .dockerignore *(Branch 06)*

## CI/CD
- [ ] GitHub Actions CI pipeline *(Branch 07)*
- [ ] Automated quality checks in CI *(Branch 07)*
- [ ] Automated test execution in CI *(Branch 07)*
- [ ] Docker image build in CI *(Branch 07)*

## Authentication & Authorization
- [ ] API key authentication *(Branch 08)*
- [ ] JWT token support *(Branch 08)*
- [ ] Role-based access control *(Branch 08)*

## Security & Guardrails
- [ ] Prompt injection protection *(Branch 09)*
- [ ] Rate limiting *(Branch 09)*
- [ ] PII detection *(Branch 09)*
- [ ] Input sanitization *(Branch 09)*

## Performance
- [ ] Load testing suite *(Branch 10)*
- [ ] Latency benchmarks for LLM calls *(Branch 10)*

## Observability
- [ ] Prometheus metrics endpoint *(Branch 11)*
- [ ] LLM cost tracking *(Branch 11)*
- [ ] Request/response metrics *(Branch 11)*

## Monitoring & Tracing
- [ ] LangSmith tracing integration *(Branch 12)*
- [ ] End-to-end trace trees *(Branch 12)*
- [ ] Per-request token and cost tracking *(Branch 12)*

## Secrets Management
- [ ] Pluggable secrets backend *(Branch 13)*
- [ ] No plaintext secrets in deployed environments *(Branch 13)*

## Cloud Deployment
- [ ] Infrastructure as Code - Terraform *(Branch 14)*
- [ ] Multi-cloud deploy scripts *(Branch 14)*
- [ ] Container registry setup *(Branch 14)*

## LLM Resilience
- [ ] Multi-provider fallback (OpenAI -> Anthropic -> local) *(Branch 15)*
- [ ] Retry with exponential backoff *(Branch 15)*
- [ ] Circuit breaker pattern *(Branch 15)*

## Production Hardening
- [ ] SSE streaming responses *(Branch 16)*
- [ ] Semantic query caching *(Branch 16)*
- [ ] Async ingestion queue *(Branch 16)*
- [ ] Production runbook *(Branch 16)*
