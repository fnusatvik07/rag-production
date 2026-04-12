"""Tests for the fallback chain orchestrator."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from rag_pipeline.llm.circuit_breaker import CircuitState
from rag_pipeline.llm.fallback import AllProvidersFailedError, FallbackChain
from rag_pipeline.llm.provider import LLMResponse


class FakeRateLimitError(Exception):
    pass


FakeRateLimitError.__name__ = "RateLimitError"


def _make_provider(name: str, response: LLMResponse | None = None, error: Exception | None = None):
    """Create a mock LLM provider."""
    provider = MagicMock()
    provider.name = name
    if error:
        provider.chat.side_effect = error
    elif response:
        provider.chat.return_value = response
    else:
        provider.chat.return_value = LLMResponse(
            text=f"answer from {name}", model="test", provider=name
        )
    return provider


class TestFallbackChain:
    def test_requires_at_least_one_provider(self):
        with pytest.raises(ValueError, match="at least one provider"):
            FallbackChain(providers=[])

    @patch("rag_pipeline.llm.fallback.retry_with_backoff")
    def test_uses_primary_provider(self, mock_retry):
        primary = _make_provider("primary")
        expected = LLMResponse(text="primary answer", model="test", provider="primary")
        mock_retry.return_value = expected

        chain = FallbackChain(providers=[primary])
        result = chain.chat("sys", "user")

        assert result.text == "primary answer"

    @patch("rag_pipeline.llm.fallback.retry_with_backoff")
    def test_falls_back_to_secondary(self, mock_retry):
        primary = _make_provider("primary")
        secondary = _make_provider("secondary")

        secondary_response = LLMResponse(
            text="secondary answer", model="test", provider="secondary"
        )
        mock_retry.side_effect = [
            Exception("primary failed"),
            secondary_response,
        ]

        chain = FallbackChain(providers=[primary, secondary])
        result = chain.chat("sys", "user")

        assert result.text == "secondary answer"

    @patch("rag_pipeline.llm.fallback.retry_with_backoff")
    def test_all_providers_fail_raises(self, mock_retry):
        p1 = _make_provider("p1")
        p2 = _make_provider("p2")
        mock_retry.side_effect = Exception("all fail")

        chain = FallbackChain(providers=[p1, p2])
        with pytest.raises(AllProvidersFailedError, match="2 providers failed"):
            chain.chat("sys", "user")

    @patch("rag_pipeline.llm.fallback.retry_with_backoff")
    def test_skips_open_circuit(self, mock_retry):
        p1 = _make_provider("p1")
        p2 = _make_provider("p2")

        expected = LLMResponse(text="p2 answer", model="test", provider="p2")
        mock_retry.return_value = expected

        chain = FallbackChain(providers=[p1, p2], failure_threshold=1)
        # Trip p1's circuit
        chain.breakers["p1"].record_failure()
        assert chain.breakers["p1"].state == CircuitState.OPEN

        result = chain.chat("sys", "user")
        assert result.text == "p2 answer"
        # retry_with_backoff should only be called once (for p2, not p1)
        assert mock_retry.call_count == 1

    @patch("rag_pipeline.llm.fallback.retry_with_backoff")
    def test_records_success_on_breaker(self, mock_retry):
        p1 = _make_provider("p1")
        expected = LLMResponse(text="answer", model="test", provider="p1")
        mock_retry.return_value = expected

        chain = FallbackChain(providers=[p1])
        # Add some failures but don't trip
        chain.breakers["p1"].record_failure()
        chain.chat("sys", "user")
        # Success should have reset the failure count
        assert chain.breakers["p1"].state == CircuitState.CLOSED

    @patch("rag_pipeline.llm.fallback.retry_with_backoff")
    def test_records_failure_on_breaker(self, mock_retry):
        p1 = _make_provider("p1")
        p2 = _make_provider("p2")

        expected = LLMResponse(text="p2 answer", model="test", provider="p2")
        mock_retry.side_effect = [Exception("p1 fail"), expected]

        chain = FallbackChain(providers=[p1, p2], failure_threshold=3)
        chain.chat("sys", "user")
        # p1 should have 1 recorded failure
        assert chain.breakers["p1"]._failure_count == 1

    @patch("rag_pipeline.llm.fallback.retry_with_backoff")
    def test_passes_temperature(self, mock_retry):
        p1 = _make_provider("p1")
        expected = LLMResponse(text="answer", model="test", provider="p1")
        mock_retry.return_value = expected

        chain = FallbackChain(providers=[p1])
        chain.chat("sys", "user", temperature=0.7)

        call_kwargs = mock_retry.call_args
        assert call_kwargs[1]["temperature"] == 0.7

    @patch("rag_pipeline.llm.fallback.retry_with_backoff")
    def test_all_circuits_open_raises(self, mock_retry):
        p1 = _make_provider("p1")
        p2 = _make_provider("p2")

        chain = FallbackChain(providers=[p1, p2], failure_threshold=1)
        chain.breakers["p1"].record_failure()
        chain.breakers["p2"].record_failure()

        with pytest.raises(AllProvidersFailedError, match="circuit open"):
            chain.chat("sys", "user")
        mock_retry.assert_not_called()


class TestFallbackChainIntegration:
    """Tests that verify the chain works with real (mocked) provider objects."""

    @patch("rag_pipeline.llm.retry.time.sleep")
    @patch(
        "rag_pipeline.llm.fallback.retry_with_backoff",
        wraps=__import__(
            "rag_pipeline.llm.retry", fromlist=["retry_with_backoff"]
        ).retry_with_backoff,
    )
    def test_real_retry_with_fallback(self, mock_retry, mock_sleep):
        """Verify retry actually retries before falling back."""
        p1 = _make_provider("p1")
        p2 = _make_provider("p2")

        # p1 always fails with a retryable error
        p1.chat.side_effect = FakeRateLimitError("rate limited")
        p2_response = LLMResponse(text="p2 works", model="test", provider="p2")
        p2.chat.return_value = p2_response

        chain = FallbackChain(providers=[p1, p2], max_retries=2)
        result = chain.chat("sys", "user")

        assert result.text == "p2 works"
        # p1 should have been called 3 times (1 initial + 2 retries)
        assert p1.chat.call_count == 3
