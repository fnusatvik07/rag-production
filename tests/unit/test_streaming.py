"""Tests for SSE streaming support."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch


class TestStreamOpenAIChat:
    @patch.dict("os.environ", {"LANGSMITH_TRACING": ""})
    @patch("openai.OpenAI")
    def test_streams_tokens_as_sse(self, mock_openai_cls):
        from rag_pipeline.streaming import stream_openai_chat

        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client

        # Create mock streaming chunks
        chunk1 = MagicMock()
        chunk1.choices = [MagicMock()]
        chunk1.choices[0].delta.content = "Hello"

        chunk2 = MagicMock()
        chunk2.choices = [MagicMock()]
        chunk2.choices[0].delta.content = " world"

        chunk3 = MagicMock()
        chunk3.choices = [MagicMock()]
        chunk3.choices[0].delta.content = None

        mock_client.chat.completions.create.return_value = iter([chunk1, chunk2, chunk3])

        events = list(
            stream_openai_chat(
                api_key="test-key",  # pragma: allowlist secret  # pragma: allowlist secret
                model="gpt-4o-mini",
                system_prompt="test",
                user_prompt="test",
            )
        )

        # Should have token events + done event
        assert len(events) == 3
        token_events = [e for e in events if '"token"' in e]
        assert len(token_events) == 2

        first = json.loads(token_events[0].removeprefix("data: ").strip())
        assert first["token"] == "Hello"

        second = json.loads(token_events[1].removeprefix("data: ").strip())
        assert second["token"] == " world"

        done_event = json.loads(events[-1].removeprefix("data: ").strip())
        assert done_event["done"] is True
        assert done_event["provider"] == "openai"

    @patch.dict("os.environ", {"LANGSMITH_TRACING": ""})
    @patch("openai.OpenAI")
    def test_streams_with_correct_format(self, mock_openai_cls):
        from rag_pipeline.streaming import stream_openai_chat

        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client

        chunk = MagicMock()
        chunk.choices = [MagicMock()]
        chunk.choices[0].delta.content = "token"
        mock_client.chat.completions.create.return_value = iter([chunk])

        events = list(
            stream_openai_chat(
                api_key="test-key",  # pragma: allowlist secret
                model="gpt-4o-mini",
                system_prompt="sys",
                user_prompt="user",
            )
        )

        # SSE format: "data: {...}\n\n"
        for event in events:
            assert event.startswith("data: ")
            assert event.endswith("\n\n")

    @patch.dict("os.environ", {"LANGSMITH_TRACING": ""})
    @patch("openai.OpenAI")
    def test_calls_openai_with_stream_true(self, mock_openai_cls):
        from rag_pipeline.streaming import stream_openai_chat

        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client
        mock_client.chat.completions.create.return_value = iter([])

        list(
            stream_openai_chat(
                api_key="test-key",  # pragma: allowlist secret
                model="gpt-4o-mini",
                system_prompt="sys",
                user_prompt="user",
                temperature=0.5,
            )
        )

        call_kwargs = mock_client.chat.completions.create.call_args[1]
        assert call_kwargs["stream"] is True
        assert call_kwargs["temperature"] == 0.5
        assert call_kwargs["model"] == "gpt-4o-mini"
