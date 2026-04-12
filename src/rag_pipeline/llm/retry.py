"""Retry with exponential backoff and jitter for transient LLM failures."""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import TypeVar

import structlog

logger = structlog.stdlib.get_logger("rag_pipeline.llm.retry")

T = TypeVar("T")

# Exceptions worth retrying (transient)
RETRYABLE_EXCEPTIONS: tuple[str, ...] = (
    "RateLimitError",
    "APITimeoutError",
    "InternalServerError",
    "APIConnectionError",
    "ServiceUnavailableError",
    "OverloadedError",
)


def _is_retryable(exc: Exception) -> bool:
    """Check if an exception is transient and worth retrying."""
    return type(exc).__name__ in RETRYABLE_EXCEPTIONS


def retry_with_backoff(
    fn: Callable[..., T],
    *args: object,
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    retryable_check: Callable[[Exception], bool] | None = None,
    **kwargs: object,
) -> T:
    """Execute ``fn`` with exponential backoff on transient failures.

    Parameters
    ----------
    fn:
        The callable to execute.
    max_retries:
        Maximum number of retry attempts (not counting the initial call).
    base_delay:
        Initial delay in seconds before first retry.
    max_delay:
        Maximum delay cap in seconds.
    retryable_check:
        Optional custom function to decide if an exception is retryable.
        Defaults to checking against ``RETRYABLE_EXCEPTIONS``.
    """
    check = retryable_check or _is_retryable
    last_exception: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            last_exception = exc
            if attempt == max_retries or not check(exc):
                raise
            jitter = random.uniform(0, base_delay)  # nosec B311
            delay = min(base_delay * (2**attempt) + jitter, max_delay)
            logger.warning(
                "llm_retry",
                attempt=attempt + 1,
                max_retries=max_retries,
                error=str(exc),
                error_type=type(exc).__name__,
                delay_seconds=round(delay, 2),
            )
            time.sleep(delay)

    # Should never reach here, but satisfy type checker
    raise last_exception  # type: ignore[misc]
