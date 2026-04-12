"""E2E tests — real pipeline, real OpenAI, real Milvus. No mocks."""

import pytest

from rag_pipeline.config import Settings
from rag_pipeline.pipeline import RagPipeline


@pytest.fixture
def pipeline():
    settings = Settings.from_env()
    p = RagPipeline(settings)
    p.store.connect()
    p.store.ensure_collection()
    return p


class TestIngestion:
    def test_ingest_txt_file(self, pipeline, sample_txt_file):
        """Ingest a .txt file and verify chunks were stored."""
        count = pipeline.ingest(sample_txt_file)
        assert count > 0

    def test_ingest_md_file(self, pipeline, sample_md_file):
        """Ingest a .md file and verify chunks were stored."""
        count = pipeline.ingest(sample_md_file)
        assert count > 0

    def test_ingest_directory(self, pipeline, sample_txt_file, sample_md_file):
        """Ingest a directory with multiple files."""
        count = pipeline.ingest(sample_txt_file.parent)
        assert count > 0


class TestAsk:
    def test_ask_returns_answer(self, pipeline):
        """Ask a question and get a non-empty answer with sources."""
        answer = pipeline.ask("What topics are covered in the documents?")
        assert len(answer.answer) > 0
        assert isinstance(answer.sources, list)

    def test_ask_returns_sources(self, pipeline):
        """Sources should have score, text, and source fields."""
        answer = pipeline.ask("What is this about?")
        if answer.sources:
            src = answer.sources[0]
            assert src.score > 0
            assert len(src.chunk.text) > 0
            assert len(src.chunk.source) > 0


class TestHealth:
    def test_health_ok(self, pipeline):
        status = pipeline.health()
        assert status.ok is True
        assert status.details["config_ok"] is True
        assert status.details["milvus"]["connected"] is True


class TestEndToEnd:
    def test_ingest_then_ask(self, pipeline, sample_txt_file):
        """Full flow: ingest a doc, then ask a question about it."""
        count = pipeline.ingest(sample_txt_file)
        assert count > 0

        answer = pipeline.ask("What is artificial intelligence?")
        assert len(answer.answer) > 0
        # The answer should reference AI-related content from the ingested file
        answer_lower = answer.answer.lower()
        assert any(
            term in answer_lower
            for term in ["artificial intelligence", "machine learning", "ai", "data"]
        )
