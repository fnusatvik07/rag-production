"""Tests for LLM provider abstraction."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from rag_pipeline.llm.provider import (
    LLMResponse,
    LocalFallbackProvider,
    OpenAIProvider,
)


class TestLLMResponse:
    def test_defaults(self):
        resp = LLMResponse(text="hello", model="gpt-4o-mini", provider="openai")
        assert resp.prompt_tokens == 0
        assert resp.completion_tokens == 0
        assert resp.latency_seconds == 0.0

    def test_full_response(self):
        resp = LLMResponse(
            text="answer",
            model="gpt-4o-mini",
            provider="openai",
            prompt_tokens=100,
            completion_tokens=50,
            latency_seconds=1.5,
        )
        assert resp.prompt_tokens == 100
        assert resp.completion_tokens == 50
        assert resp.latency_seconds == 1.5


class TestOpenAIProvider:
    @patch.dict("os.environ", {"LANGSMITH_TRACING": ""})
    @patch("openai.OpenAI")
    def test_chat_returns_llm_response(self, mock_openai_cls):
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client

        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 100
        mock_usage.completion_tokens = 50

        mock_choice = MagicMock()
        mock_choice.message.content = "Test answer"

        mock_response = MagicMock()
        mock_response.usage = mock_usage
        mock_response.choices = [mock_choice]
        mock_client.chat.completions.create.return_value = mock_response

        provider = OpenAIProvider(api_key="test-key", model="gpt-4o-mini")
        result = provider.chat("system", "user prompt")

        assert isinstance(result, LLMResponse)
        assert result.text == "Test answer"
        assert result.provider == "openai"
        assert result.model == "gpt-4o-mini"
        assert result.prompt_tokens == 100
        assert result.completion_tokens == 50

    @patch.dict("os.environ", {"LANGSMITH_TRACING": ""})
    @patch("openai.OpenAI")
    def test_health_check_returns_true(self, mock_openai_cls):
        provider = OpenAIProvider(api_key="test-key")
        assert provider.health_check() is True

    def test_name_is_openai(self):
        assert OpenAIProvider.name == "openai"


class TestLocalFallbackProvider:
    def test_returns_degradation_message(self):
        provider = LocalFallbackProvider()
        result = provider.chat("system", "user prompt")
        assert isinstance(result, LLMResponse)
        assert "unable to generate" in result.text.lower()
        assert result.provider == "local_fallback"
        assert result.model == "none"

    def test_name_is_local_fallback(self):
        assert LocalFallbackProvider.name == "local_fallback"

    def test_health_check_returns_true(self):
        provider = LocalFallbackProvider()
        assert provider.health_check() is True


class TestAnthropicProvider:
    @patch("anthropic.Anthropic")
    def test_chat_returns_llm_response(self, mock_anthropic_cls):
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client

        mock_usage = MagicMock()
        mock_usage.input_tokens = 200
        mock_usage.output_tokens = 80

        mock_content = MagicMock()
        mock_content.text = "Claude answer"

        mock_response = MagicMock()
        mock_response.usage = mock_usage
        mock_response.content = [mock_content]
        mock_client.messages.create.return_value = mock_response

        from rag_pipeline.llm.provider import AnthropicProvider

        provider = AnthropicProvider(api_key="test-key", model="claude-sonnet-4-20250514")
        result = provider.chat("system", "user prompt")

        assert isinstance(result, LLMResponse)
        assert result.text == "Claude answer"
        assert result.provider == "anthropic"
        assert result.prompt_tokens == 200
        assert result.completion_tokens == 80

    def test_name_is_anthropic(self):
        from rag_pipeline.llm.provider import AnthropicProvider

        assert AnthropicProvider.name == "anthropic"
