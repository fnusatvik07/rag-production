"""Prometheus metrics for the RAG pipeline.

Exposes:
- HTTP request metrics (count, latency by method/path/status)
- LLM call metrics (count, latency, tokens, cost by model/operation)
- RAG pipeline metrics (ingestion, retrieval, generation)
- Prompt version tracking

All metrics are registered in a dedicated CollectorRegistry so they
don't collide with the default registry during tests.
"""

from __future__ import annotations

from prometheus_client import CollectorRegistry, Counter, Histogram, Info

# ---------------------------------------------------------------------------
# Registry — dedicated registry (avoids default-registry collisions in tests)
# ---------------------------------------------------------------------------

REGISTRY = CollectorRegistry()

# ---------------------------------------------------------------------------
# HTTP metrics
# ---------------------------------------------------------------------------

HTTP_REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
    registry=REGISTRY,
)

HTTP_REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
    registry=REGISTRY,
)

# ---------------------------------------------------------------------------
# LLM metrics
# ---------------------------------------------------------------------------

LLM_REQUEST_COUNT = Counter(
    "llm_requests_total",
    "Total LLM API requests",
    ["model", "operation"],  # operation: embedding, chat
    registry=REGISTRY,
)

LLM_REQUEST_LATENCY = Histogram(
    "llm_request_duration_seconds",
    "LLM API request latency in seconds",
    ["model", "operation"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0],
    registry=REGISTRY,
)

LLM_TOKENS_USED = Counter(
    "llm_tokens_total",
    "Total LLM tokens consumed",
    ["model", "operation", "token_type"],  # token_type: prompt, completion
    registry=REGISTRY,
)

LLM_COST_DOLLARS = Counter(
    "llm_cost_dollars_total",
    "Estimated LLM cost in USD",
    ["model", "operation"],
    registry=REGISTRY,
)

# ---------------------------------------------------------------------------
# RAG pipeline metrics
# ---------------------------------------------------------------------------

DOCUMENTS_INGESTED = Counter(
    "rag_documents_ingested_total",
    "Total documents ingested",
    registry=REGISTRY,
)

CHUNKS_CREATED = Counter(
    "rag_chunks_created_total",
    "Total chunks created during ingestion",
    registry=REGISTRY,
)

RETRIEVAL_LATENCY = Histogram(
    "rag_retrieval_duration_seconds",
    "Vector retrieval latency in seconds",
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
    registry=REGISTRY,
)

GENERATION_LATENCY = Histogram(
    "rag_generation_duration_seconds",
    "LLM generation latency in seconds",
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
    registry=REGISTRY,
)

CHAT_QUESTIONS_TOTAL = Counter(
    "rag_chat_questions_total",
    "Total chat questions asked",
    registry=REGISTRY,
)

# ---------------------------------------------------------------------------
# Prompt versioning
# ---------------------------------------------------------------------------

PROMPT_VERSION_INFO = Info(
    "rag_prompt_version",
    "Current prompt template version",
    registry=REGISTRY,
)

# Current prompt version — update when changing the system prompt
PROMPT_VERSION = "v1.0"
PROMPT_TEMPLATE = (
    "Answer the user's question using ONLY the context provided.\n"
    "If the context doesn't contain the answer, say so.\n"
    "Cite the source document and page number when possible."
)

# Set the info metric
PROMPT_VERSION_INFO.info({"version": PROMPT_VERSION, "template_hash": str(hash(PROMPT_TEMPLATE))})

# ---------------------------------------------------------------------------
# Cost estimation (per 1K tokens, approximate)
# ---------------------------------------------------------------------------

# Prices as of 2024 — update as pricing changes
_COST_PER_1K_TOKENS: dict[str, dict[str, float]] = {
    "text-embedding-ada-002": {"prompt": 0.0001, "completion": 0.0},
    "gpt-4o-mini": {"prompt": 0.00015, "completion": 0.0006},
    "gpt-4o": {"prompt": 0.0025, "completion": 0.01},
    "gpt-4": {"prompt": 0.03, "completion": 0.06},
    "gpt-3.5-turbo": {"prompt": 0.0005, "completion": 0.0015},
}


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Estimate the cost of an LLM call in USD."""
    pricing = _COST_PER_1K_TOKENS.get(model, {"prompt": 0.001, "completion": 0.002})
    cost = (prompt_tokens / 1000) * pricing["prompt"] + (completion_tokens / 1000) * pricing[
        "completion"
    ]
    return cost


def record_llm_usage(
    model: str,
    operation: str,
    latency_seconds: float,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
) -> None:
    """Record all metrics for a single LLM API call."""
    LLM_REQUEST_COUNT.labels(model=model, operation=operation).inc()
    LLM_REQUEST_LATENCY.labels(model=model, operation=operation).observe(latency_seconds)

    if prompt_tokens:
        LLM_TOKENS_USED.labels(  # nosec B106 — not a password, it's a metric label
            model=model, operation=operation, token_type="prompt"
        ).inc(prompt_tokens)
    if completion_tokens:
        LLM_TOKENS_USED.labels(  # nosec B106 — not a password, it's a metric label
            model=model, operation=operation, token_type="completion"
        ).inc(completion_tokens)

    cost = estimate_cost(model, prompt_tokens, completion_tokens)
    if cost > 0:
        LLM_COST_DOLLARS.labels(model=model, operation=operation).inc(cost)
