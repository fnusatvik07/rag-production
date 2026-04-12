"""Circuit breaker pattern to prevent cascading LLM provider failures."""

from __future__ import annotations

import threading
import time
from enum import Enum

import structlog

logger = structlog.stdlib.get_logger("rag_pipeline.llm.circuit_breaker")


class CircuitState(str, Enum):
    CLOSED = "closed"  # Normal operation — requests flow through
    OPEN = "open"  # Failing — reject requests immediately
    HALF_OPEN = "half_open"  # Testing recovery — allow one request


class CircuitOpenError(Exception):
    """Raised when the circuit breaker is open and calls are rejected."""

    def __init__(self, provider: str, retry_after: float) -> None:
        self.provider = provider
        self.retry_after = retry_after
        super().__init__(f"Circuit open for {provider}, retry after {retry_after:.1f}s")


class CircuitBreaker:
    """Thread-safe circuit breaker for an LLM provider.

    Parameters
    ----------
    provider_name:
        Identifier for the provider this breaker protects.
    failure_threshold:
        Number of consecutive failures before opening the circuit.
    recovery_timeout:
        Seconds to wait in OPEN state before allowing a test request.
    """

    def __init__(
        self,
        provider_name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
    ) -> None:
        self.provider_name = provider_name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time: float = 0.0
        self._lock = threading.Lock()

    @property
    def state(self) -> CircuitState:
        with self._lock:
            if self._state == CircuitState.OPEN:
                if time.monotonic() - self._last_failure_time >= self.recovery_timeout:
                    self._state = CircuitState.HALF_OPEN
                    logger.info(
                        "circuit_half_open",
                        provider=self.provider_name,
                    )
            return self._state

    def allow_request(self) -> bool:
        """Check if a request should be allowed through."""
        return self.state != CircuitState.OPEN

    def record_success(self) -> None:
        """Record a successful call — reset failure count and close circuit."""
        with self._lock:
            self._failure_count = 0
            if self._state != CircuitState.CLOSED:
                logger.info(
                    "circuit_closed",
                    provider=self.provider_name,
                    reason="success_after_half_open",
                )
            self._state = CircuitState.CLOSED

    def record_failure(self) -> None:
        """Record a failed call — open circuit if threshold reached."""
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.monotonic()
            if self._failure_count >= self.failure_threshold:
                if self._state != CircuitState.OPEN:
                    logger.warning(
                        "circuit_opened",
                        provider=self.provider_name,
                        failures=self._failure_count,
                        recovery_timeout=self.recovery_timeout,
                    )
                self._state = CircuitState.OPEN

    def reset(self) -> None:
        """Manually reset the circuit breaker to closed state."""
        with self._lock:
            self._failure_count = 0
            self._state = CircuitState.CLOSED
            self._last_failure_time = 0.0
