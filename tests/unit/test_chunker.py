"""Unit tests for TokenChunker — real tiktoken, no mocks."""

from rag_pipeline.ingestion.chunker import TokenChunker


class TestTokenChunker:
    def setup_method(self):
        self.chunker = TokenChunker(
            model="text-embedding-ada-002", chunk_size_tokens=50, chunk_overlap_tokens=10
        )

    def test_single_short_doc(self):
        """A doc shorter than chunk_size should produce exactly 1 chunk."""
        docs = [{"doc_id": "d1", "source": "test.txt", "page": 1, "text": "Hello world"}]
        chunks = self.chunker.split(docs)
        assert len(chunks) == 1
        assert chunks[0].doc_id == "d1"
        assert "Hello world" in chunks[0].text

    def test_long_doc_produces_multiple_chunks(self):
        """A long doc should be split into multiple overlapping chunks."""
        long_text = " ".join(["word"] * 200)  # ~200 tokens
        docs = [{"doc_id": "d2", "source": "long.txt", "page": 1, "text": long_text}]
        chunks = self.chunker.split(docs)
        assert len(chunks) > 1

    def test_chunk_ids_are_unique(self):
        """Each chunk should get a unique chunk_id."""
        long_text = " ".join(["token"] * 200)
        docs = [{"doc_id": "d3", "source": "test.txt", "page": 1, "text": long_text}]
        chunks = self.chunker.split(docs)
        ids = [c.chunk_id for c in chunks]
        assert len(ids) == len(set(ids))

    def test_chunk_ids_are_deterministic(self):
        """Same input should produce the same chunk IDs."""
        docs = [
            {
                "doc_id": "d4",
                "source": "test.txt",
                "page": 1,
                "text": "Deterministic test content here",
            }
        ]
        chunks_a = self.chunker.split(docs)
        chunks_b = self.chunker.split(docs)
        assert [c.chunk_id for c in chunks_a] == [c.chunk_id for c in chunks_b]

    def test_empty_docs(self):
        """Empty input should return empty output."""
        assert self.chunker.split([]) == []

    def test_multiple_docs(self):
        """Multiple docs should all get chunked."""
        docs = [
            {"doc_id": "d5", "source": "a.txt", "page": 1, "text": "First document content."},
            {"doc_id": "d6", "source": "b.txt", "page": 1, "text": "Second document content."},
        ]
        chunks = self.chunker.split(docs)
        doc_ids = set(c.doc_id for c in chunks)
        assert "d5" in doc_ids
        assert "d6" in doc_ids

    def test_overlap_creates_shared_content(self):
        """With overlap, consecutive chunks should share some tokens."""
        long_text = " ".join([f"word{i}" for i in range(150)])
        docs = [{"doc_id": "d7", "source": "test.txt", "page": 1, "text": long_text}]
        chunks = self.chunker.split(docs)
        if len(chunks) >= 2:
            # Last tokens of chunk 0 should appear at start of chunk 1
            words_0 = chunks[0].text.split()
            words_1 = chunks[1].text.split()
            overlap = set(words_0[-5:]) & set(words_1[:15])
            assert len(overlap) > 0

    def test_chunk_index_increments(self):
        """chunk_index should increment for each chunk in a doc."""
        long_text = " ".join(["test"] * 200)
        docs = [{"doc_id": "d8", "source": "test.txt", "page": 1, "text": long_text}]
        chunks = self.chunker.split(docs)
        indices = [c.chunk_index for c in chunks]
        assert indices == list(range(len(chunks)))
