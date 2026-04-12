"""LLM provider abstraction for multi-provider fallback."""

from __future__ import annotations

import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass

import structlog
from langsmith import wrappers

from rag_pipeline.metrics import GENERATION_LATENCY, record_llm_usage

logger = structlog.stdlib.get_logger("rag_pipeline.llm.provider")


@dataclass
class LLMResponse:
    """Unified response from any LLM provider."""

    text: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_seconds: float = 0.0


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    name: str

    @abstractmethod
    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> LLMResponse:
        """Send a chat completion request."""

    def health_check(self) -> bool:
        """Quick check if the provider is reachable. Override for real checks."""
        return True


class OpenAIProvider(LLMProvider):
    """OpenAI chat completion provider."""

    name = "openai"

    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        if os.environ.get("LANGSMITH_TRACING", "").lower() == "true":
            client = wrappers.wrap_openai(client)
        self.client = client
        self.model = model

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> LLMResponse:
        start = time.perf_counter()
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )
        latency = time.perf_counter() - start
        GENERATION_LATENCY.observe(latency)

        usage = response.usage
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0

        record_llm_usage(
            model=self.model,
            operation="chat",
            latency_seconds=latency,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

        text = response.choices[0].message.content or "No answer generated."
        return LLMResponse(
            text=text,
            model=self.model,
            provider=self.name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_seconds=latency,
        )


class AnthropicProvider(LLMProvider):
    """Anthropic Claude chat completion provider."""

    name = "anthropic"

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514") -> None:
        try:
            import anthropic

            self.client = anthropic.Anthropic(api_key=api_key)
        except ImportError:
            raise ImportError(
                "anthropic package is required for AnthropicProvider. "
                "Install with: uv add anthropic"
            )
        self.model = model

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> LLMResponse:
        start = time.perf_counter()
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            temperature=temperature,
        )
        latency = time.perf_counter() - start
        GENERATION_LATENCY.observe(latency)

        prompt_tokens = response.usage.input_tokens
        completion_tokens = response.usage.output_tokens

        record_llm_usage(
            model=self.model,
            operation="chat",
            latency_seconds=latency,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

        text = response.content[0].text if response.content else "No answer generated."
        return LLMResponse(
            text=text,
            model=self.model,
            provider=self.name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_seconds=latency,
        )


class LocalFallbackProvider(LLMProvider):
    """Last-resort provider that returns a graceful degradation message.

    Used when all external LLM providers are unavailable.
    """

    name = "local_fallback"

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> LLMResponse:
        logger.warning("local_fallback_used", reason="all LLM providers unavailable")
        return LLMResponse(
            text=(
                "I'm currently unable to generate an AI response because all LLM providers "
                "are temporarily unavailable. Please try again shortly. "
                "Your question has been logged and will be answered when service resumes."
            ),
            model="none",
            provider=self.name,
        )
