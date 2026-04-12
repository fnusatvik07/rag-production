"""Fallback chain: tries LLM providers in order with retry + circuit breaking."""

from __future__ import annotations

import structlog

from rag_pipeline.llm.circuit_breaker import CircuitBreaker
from rag_pipeline.llm.provider import LLMProvider, LLMResponse
from rag_pipeline.llm.retry import retry_with_backoff

logger = structlog.stdlib.get_logger("rag_pipeline.llm.fallback")


class AllProvidersFailedError(Exception):
    """Raised when every provider in the fallback chain has failed."""


class FallbackChain:
    """Orchestrates LLM calls across multiple providers with retry and circuit breaking.

    Parameters
    ----------
    providers:
        Ordered list of LLM providers to try (first = primary).
    max_retries:
        Max retry attempts per provider for transient errors.
    failure_threshold:
        Consecutive failures before a provider's circuit opens.
    recovery_timeout:
        Seconds before a tripped circuit allows a test request.
    """

    def __init__(
        self,
        providers: list[LLMProvider],
        max_retries: int = 3,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
    ) -> None:
        if not providers:
            raise ValueError("FallbackChain requires at least one provider")
        self.providers = providers
        self.max_retries = max_retries
        self.breakers: dict[str, CircuitBreaker] = {
            p.name: CircuitBreaker(
                provider_name=p.name,
                failure_threshold=failure_threshold,
                recovery_timeout=recovery_timeout,
            )
            for p in providers
        }

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
    ) -> LLMResponse:
        """Try each provider in order until one succeeds.

        For each provider:
        1. Check circuit breaker — skip if open.
        2. Call with retry + exponential backoff.
        3. On success: record success, return response.
        4. On failure: record failure, move to next provider.
        """
        errors: list[tuple[str, str]] = []

        for provider in self.providers:
            breaker = self.breakers[provider.name]

            if not breaker.allow_request():
                logger.info("provider_skipped_circuit_open", provider=provider.name)
                errors.append((provider.name, "circuit open"))
                continue

            try:
                response = retry_with_backoff(
                    provider.chat,
                    system_prompt,
                    user_prompt,
                    temperature=temperature,
                    max_retries=self.max_retries,
                )
                breaker.record_success()
                if provider != self.providers[0]:
                    logger.info(
                        "fallback_provider_used",
                        provider=provider.name,
                        primary=self.providers[0].name,
                    )
                return response

            except Exception as exc:
                breaker.record_failure()
                logger.warning(
                    "provider_failed",
                    provider=provider.name,
                    error=str(exc),
                    error_type=type(exc).__name__,
                )
                errors.append((provider.name, str(exc)))

        raise AllProvidersFailedError(
            f"All {len(self.providers)} providers failed: "
            + "; ".join(f"{name}: {err}" for name, err in errors)
        )
