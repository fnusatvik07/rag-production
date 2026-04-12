"""Unit tests for data models."""

from rag_pipeline.models import Answer, Chunk, HealthStatus, RetrievedChunk


class TestChunk:
    def test_creation(self):
        c = Chunk(
            chunk_id="id1", doc_id="doc1", source="file.pdf", page=1, chunk_index=0, text="hello"
        )
        assert c.chunk_id == "id1"
        assert c.text == "hello"
        assert c.page == 1

    def test_fields(self):
        c = Chunk(chunk_id="x", doc_id="d", source="s", page=2, chunk_index=3, text="t")
        assert c.doc_id == "d"
        assert c.chunk_index == 3


class TestRetrievedChunk:
    def test_creation(self, sample_chunk):
        rc = RetrievedChunk(chunk=sample_chunk, score=0.88)
        assert rc.score == 0.88
        assert rc.chunk.chunk_id == "test-001"


class TestAnswer:
    def test_creation(self, sample_retrieved_chunk):
        a = Answer(question="What?", answer="This.", sources=[sample_retrieved_chunk])
        assert a.question == "What?"
        assert len(a.sources) == 1


class TestHealthStatus:
    def test_creation(self):
        h = HealthStatus(ok=True, details={"milvus": "connected"})
        assert h.ok is True
        assert h.details["milvus"] == "connected"
