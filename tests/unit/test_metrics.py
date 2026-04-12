"""Unit tests for Prometheus metrics module."""

from prometheus_client import generate_latest

from rag_pipeline.metrics import (
    CHAT_QUESTIONS_TOTAL,
    CHUNKS_CREATED,
    DOCUMENTS_INGESTED,
    HTTP_REQUEST_COUNT,
    HTTP_REQUEST_LATENCY,
    LLM_COST_DOLLARS,
    LLM_REQUEST_COUNT,
    LLM_REQUEST_LATENCY,
    LLM_TOKENS_USED,
    PROMPT_VERSION,
    REGISTRY,
    estimate_cost,
    record_llm_usage,
)


class TestMetricsRegistry:
    def test_registry_exists(self):
        assert REGISTRY is not None

    def test_generate_latest_returns_bytes(self):
        output = generate_latest(REGISTRY)
        assert isinstance(output, bytes)
        assert len(output) > 0

    def test_metrics_output_contains_expected_names(self):
        text = generate_latest(REGISTRY).decode()
        assert "http_requests_total" in text
        assert "http_request_duration_seconds" in text
        assert "llm_requests_total" in text
        assert "llm_cost_dollars_total" in text
        assert "rag_documents_ingested_total" in text
        assert "rag_chat_questions_total" in text
        assert "rag_prompt_version_info" in text


class TestHTTPMetrics:
    def test_request_count_increments(self):
        before = HTTP_REQUEST_COUNT.labels(method="GET", path="/test", status=200)._value.get()
        HTTP_REQUEST_COUNT.labels(method="GET", path="/test", status=200).inc()
        after = HTTP_REQUEST_COUNT.labels(method="GET", path="/test", status=200)._value.get()
        assert after == before + 1

    def test_request_latency_observes(self):
        HTTP_REQUEST_LATENCY.labels(method="GET", path="/test").observe(0.5)
        # Should not raise


class TestLLMMetrics:
    def test_request_count_by_model(self):
        before = LLM_REQUEST_COUNT.labels(model="gpt-4o-mini", operation="chat")._value.get()
        LLM_REQUEST_COUNT.labels(model="gpt-4o-mini", operation="chat").inc()
        after = LLM_REQUEST_COUNT.labels(model="gpt-4o-mini", operation="chat")._value.get()
        assert after == before + 1

    def test_latency_observes(self):
        LLM_REQUEST_LATENCY.labels(model="gpt-4o-mini", operation="chat").observe(1.5)

    def test_tokens_tracked(self):
        before = LLM_TOKENS_USED.labels(
            model="gpt-4o-mini", operation="chat", token_type="prompt"
        )._value.get()
        LLM_TOKENS_USED.labels(model="gpt-4o-mini", operation="chat", token_type="prompt").inc(100)
        after = LLM_TOKENS_USED.labels(
            model="gpt-4o-mini", operation="chat", token_type="prompt"
        )._value.get()
        assert after == before + 100


class TestCostEstimation:
    def test_known_model_cost(self):
        cost = estimate_cost("gpt-4o-mini", prompt_tokens=1000, completion_tokens=500)
        # gpt-4o-mini: 0.00015/1K prompt + 0.0006/1K completion
        expected = 0.00015 + 0.0003
        assert abs(cost - expected) < 0.0001

    def test_embedding_cost(self):
        cost = estimate_cost("text-embedding-ada-002", prompt_tokens=1000, completion_tokens=0)
        expected = 0.0001
        assert abs(cost - expected) < 0.00001

    def test_unknown_model_uses_default(self):
        cost = estimate_cost("unknown-model", prompt_tokens=1000, completion_tokens=1000)
        # Default: 0.001/1K prompt + 0.002/1K completion
        expected = 0.001 + 0.002
        assert abs(cost - expected) < 0.0001


class TestRecordLLMUsage:
    def test_record_increments_all_metrics(self):
        count_before = LLM_REQUEST_COUNT.labels(model="test-model", operation="test")._value.get()
        cost_before = LLM_COST_DOLLARS.labels(model="test-model", operation="test")._value.get()

        record_llm_usage(
            model="test-model",
            operation="test",
            latency_seconds=1.0,
            prompt_tokens=500,
            completion_tokens=200,
        )

        count_after = LLM_REQUEST_COUNT.labels(model="test-model", operation="test")._value.get()
        cost_after = LLM_COST_DOLLARS.labels(model="test-model", operation="test")._value.get()

        assert count_after == count_before + 1
        assert cost_after > cost_before


class TestRAGMetrics:
    def test_documents_ingested_increments(self):
        before = DOCUMENTS_INGESTED._value.get()
        DOCUMENTS_INGESTED.inc()
        after = DOCUMENTS_INGESTED._value.get()
        assert after == before + 1

    def test_chunks_created_increments(self):
        before = CHUNKS_CREATED._value.get()
        CHUNKS_CREATED.inc(10)
        after = CHUNKS_CREATED._value.get()
        assert after == before + 10

    def test_chat_questions_increments(self):
        before = CHAT_QUESTIONS_TOTAL._value.get()
        CHAT_QUESTIONS_TOTAL.inc()
        after = CHAT_QUESTIONS_TOTAL._value.get()
        assert after == before + 1


class TestPromptVersioning:
    def test_prompt_version_set(self):
        assert PROMPT_VERSION == "v1.0"

    def test_prompt_version_in_metrics(self):
        text = generate_latest(REGISTRY).decode()
        assert "rag_prompt_version_info" in text
        assert 'version="v1.0"' in text
