"""Tests for retry with exponential backoff."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from rag_pipeline.llm.retry import _is_retryable, retry_with_backoff


class FakeRateLimitError(Exception):
    pass


FakeRateLimitError.__name__ = "RateLimitError"


class FakeAPITimeoutError(Exception):
    pass


FakeAPITimeoutError.__name__ = "APITimeoutError"


class FakeAuthenticationError(Exception):
    pass


FakeAuthenticationError.__name__ = "AuthenticationError"


class TestIsRetryable:
    def test_rate_limit_is_retryable(self):
        assert _is_retryable(FakeRateLimitError("rate limited")) is True

    def test_timeout_is_retryable(self):
        assert _is_retryable(FakeAPITimeoutError("timeout")) is True

    def test_auth_error_is_not_retryable(self):
        assert _is_retryable(FakeAuthenticationError("bad key")) is False

    def test_generic_error_is_not_retryable(self):
        assert _is_retryable(ValueError("oops")) is False


class TestRetryWithBackoff:
    @patch("rag_pipeline.llm.retry.time.sleep")
    def test_succeeds_first_try(self, mock_sleep):
        fn = MagicMock(return_value="ok")
        result = retry_with_backoff(fn, max_retries=3)
        assert result == "ok"
        fn.assert_called_once()
        mock_sleep.assert_not_called()

    @patch("rag_pipeline.llm.retry.time.sleep")
    def test_retries_on_transient_error(self, mock_sleep):
        fn = MagicMock(side_effect=[FakeRateLimitError("rate limited"), "ok"])
        result = retry_with_backoff(fn, max_retries=3)
        assert result == "ok"
        assert fn.call_count == 2
        assert mock_sleep.call_count == 1

    @patch("rag_pipeline.llm.retry.time.sleep")
    def test_raises_after_max_retries(self, mock_sleep):
        fn = MagicMock(side_effect=FakeRateLimitError("rate limited"))
        with pytest.raises(FakeRateLimitError):
            retry_with_backoff(fn, max_retries=2)
        assert fn.call_count == 3  # initial + 2 retries

    @patch("rag_pipeline.llm.retry.time.sleep")
    def test_no_retry_on_non_transient_error(self, mock_sleep):
        fn = MagicMock(side_effect=FakeAuthenticationError("bad key"))
        with pytest.raises(FakeAuthenticationError):
            retry_with_backoff(fn, max_retries=3)
        fn.assert_called_once()
        mock_sleep.assert_not_called()

    @patch("rag_pipeline.llm.retry.time.sleep")
    def test_backoff_delay_increases(self, mock_sleep):
        fn = MagicMock(
            side_effect=[
                FakeRateLimitError("1"),
                FakeRateLimitError("2"),
                FakeRateLimitError("3"),
                "ok",
            ]
        )
        retry_with_backoff(fn, max_retries=3, base_delay=1.0)
        assert mock_sleep.call_count == 3
        delays = [call.args[0] for call in mock_sleep.call_args_list]
        # Delays should generally increase (with jitter, so check lower bound)
        assert delays[0] >= 1.0  # 2^0 * 1.0 + jitter
        assert delays[1] >= 2.0  # 2^1 * 1.0 + jitter

    @patch("rag_pipeline.llm.retry.time.sleep")
    def test_delay_capped_at_max(self, mock_sleep):
        fn = MagicMock(
            side_effect=[
                FakeRateLimitError("1"),
                FakeRateLimitError("2"),
                FakeRateLimitError("3"),
                "ok",
            ]
        )
        retry_with_backoff(fn, max_retries=3, base_delay=10.0, max_delay=15.0)
        delays = [call.args[0] for call in mock_sleep.call_args_list]
        for d in delays:
            assert d <= 15.0

    @patch("rag_pipeline.llm.retry.time.sleep")
    def test_custom_retryable_check(self, mock_sleep):
        fn = MagicMock(side_effect=[ValueError("custom"), "ok"])
        result = retry_with_backoff(
            fn,
            max_retries=3,
            retryable_check=lambda e: isinstance(e, ValueError),
        )
        assert result == "ok"
        assert fn.call_count == 2

    @patch("rag_pipeline.llm.retry.time.sleep")
    def test_passes_args_and_kwargs(self, mock_sleep):
        fn = MagicMock(return_value="result")
        retry_with_backoff(fn, "arg1", "arg2", max_retries=1, key="val")
        fn.assert_called_once_with("arg1", "arg2", key="val")
