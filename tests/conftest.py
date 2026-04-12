"""Shared fixtures for all test suites."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from rag_pipeline.api import app
from rag_pipeline.config import Settings
from rag_pipeline.models import Chunk, RetrievedChunk
from rag_pipeline.pipeline import RagPipeline


@pytest.fixture
def settings() -> Settings:
    """Real Settings loaded from .env — no mocks."""
    return Settings.from_env()


@pytest.fixture
def pipeline(settings: Settings) -> RagPipeline:
    """Real RagPipeline connected to Milvus — no mocks."""
    p = RagPipeline(settings)
    p.store.connect()
    p.store.ensure_collection()
    return p


@pytest.fixture
def sample_chunk() -> Chunk:
    return Chunk(
        chunk_id="test-001",
        doc_id="doc-abc",
        source="test.pdf",
        page=1,
        chunk_index=0,
        text="This is a test chunk for unit testing.",
    )


@pytest.fixture
def sample_retrieved_chunk(sample_chunk: Chunk) -> RetrievedChunk:
    return RetrievedChunk(chunk=sample_chunk, score=0.95)


@pytest.fixture
def tmp_dir():
    """Temporary directory that is cleaned up after the test."""
    d = tempfile.mkdtemp()
    yield Path(d)
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture
def sample_txt_file(tmp_dir: Path) -> Path:
    """Create a sample .txt file for testing."""
    f = tmp_dir / "sample.txt"
    f.write_text(
        "Artificial intelligence is transforming how businesses operate. "
        "Machine learning models can analyze vast amounts of data to identify patterns. "
        "Natural language processing enables computers to understand human language. "
        "Deep learning has achieved remarkable results in image recognition. "
        "Reinforcement learning allows agents to learn optimal strategies through trial and error."
    )
    return f


@pytest.fixture
def sample_md_file(tmp_dir: Path) -> Path:
    """Create a sample .md file for testing."""
    f = tmp_dir / "notes.md"
    f.write_text(
        "# Project Notes\n\n"
        "## Overview\n"
        "This project implements a RAG pipeline for document Q&A.\n\n"
        "## Architecture\n"
        "The system uses OpenAI embeddings and Milvus for vector storage.\n"
    )
    return f


@pytest.fixture
async def async_client():
    """Async HTTP client for testing FastAPI endpoints (no mocks)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
