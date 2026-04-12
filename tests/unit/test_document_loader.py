"""Unit tests for document_loader — real file I/O, no mocks."""

import pytest

from rag_pipeline.ingestion.document_loader import load_documents


class TestLoadDocuments:
    def test_load_txt_file(self, sample_txt_file):
        docs = load_documents(sample_txt_file)
        assert len(docs) == 1
        assert docs[0]["source"] == "sample.txt"
        assert docs[0]["page"] == 1
        assert "Artificial intelligence" in docs[0]["text"]
        assert len(docs[0]["doc_id"]) == 16

    def test_load_md_file(self, sample_md_file):
        docs = load_documents(sample_md_file)
        assert len(docs) == 1
        assert docs[0]["source"] == "notes.md"
        assert "RAG pipeline" in docs[0]["text"]

    def test_load_directory(self, sample_txt_file, sample_md_file):
        """Loading a directory should find all supported files."""
        docs = load_documents(sample_txt_file.parent)
        assert len(docs) == 2
        sources = {d["source"] for d in docs}
        assert "sample.txt" in sources
        assert "notes.md" in sources

    def test_nonexistent_path_raises(self, tmp_dir):
        with pytest.raises(FileNotFoundError):
            load_documents(tmp_dir / "nonexistent")

    def test_unsupported_file_skipped(self, tmp_dir):
        """Files with unsupported extensions should be ignored."""
        (tmp_dir / "data.csv").write_text("a,b,c")
        docs = load_documents(tmp_dir)
        assert len(docs) == 0

    def test_doc_id_is_stable(self, sample_txt_file):
        """Same file should always produce the same doc_id."""
        docs_a = load_documents(sample_txt_file)
        docs_b = load_documents(sample_txt_file)
        assert docs_a[0]["doc_id"] == docs_b[0]["doc_id"]
