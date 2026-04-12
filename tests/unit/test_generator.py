"""Tests for the updated AnswerGenerator with fallback chain."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from rag_pipeline.generation.generator import AnswerGenerator
from rag_pipeline.llm.fallback import FallbackChain
from rag_pipeline.llm.provider import LLMResponse
from rag_pipeline.models import Answer, Chunk, RetrievedChunk


def _make_chunk(text: str = "test chunk", source: str = "doc.pdf", page: int = 1) -> RetrievedChunk:
    return RetrievedChunk(
        chunk=Chunk(
            chunk_id="chunk-1",
            text=text,
            source=source,
            page=page,
            chunk_index=0,
            doc_id="doc1",
        ),
        score=0.95,
    )


class TestAnswerGenerator:
    def test_requires_chain_or_providers(self):
        with pytest.raises(ValueError, match="Either fallback_chain or providers"):
            AnswerGenerator()

    def test_generate_with_fallback_chain(self):
        mock_chain = MagicMock(spec=FallbackChain)
        mock_chain.chat.return_value = LLMResponse(
            text="Generated answer", model="gpt-4o-mini", provider="openai"
        )

        gen = AnswerGenerator(fallback_chain=mock_chain)
        result = gen.generate("What is RAG?", [_make_chunk()])

        assert isinstance(result, Answer)
        assert result.answer == "Generated answer"
        assert result.question == "What is RAG?"
        mock_chain.chat.assert_called_once()

    def test_generate_with_providers_list(self):
        mock_provider = MagicMock()
        mock_provider.name = "mock"
        mock_provider.chat.return_value = LLMResponse(
            text="Answer from mock", model="test", provider="mock"
        )

        # When passing providers, it creates an internal FallbackChain
        gen = AnswerGenerator(providers=[mock_provider])
        assert isinstance(gen.chain, FallbackChain)

    def test_build_context_empty(self):
        result = AnswerGenerator._build_context([])
        assert result == "No context found."

    def test_build_context_with_chunks(self):
        chunks = [_make_chunk("hello world"), _make_chunk("foo bar")]
        result = AnswerGenerator._build_context(chunks)
        assert "hello world" in result
        assert "foo bar" in result
        assert "[1]" in result
        assert "[2]" in result

    def test_generate_passes_system_prompt(self):
        mock_chain = MagicMock(spec=FallbackChain)
        mock_chain.chat.return_value = LLMResponse(text="answer", model="test", provider="test")

        gen = AnswerGenerator(fallback_chain=mock_chain)
        gen.generate("question", [])

        call_kwargs = mock_chain.chat.call_args
        assert "RAG assistant" in call_kwargs[1]["system_prompt"]
