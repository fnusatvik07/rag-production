"""Tests for the semantic query cache."""

from __future__ import annotations

import time

from rag_pipeline.cache import SemanticCache, _cosine_similarity


class TestCosineSimilarity:
    def test_identical_vectors(self):
        v = [1.0, 0.0, 0.0]
        assert abs(_cosine_similarity(v, v) - 1.0) < 1e-6

    def test_orthogonal_vectors(self):
        a = [1.0, 0.0, 0.0]
        b = [0.0, 1.0, 0.0]
        assert abs(_cosine_similarity(a, b)) < 1e-6

    def test_opposite_vectors(self):
        a = [1.0, 0.0]
        b = [-1.0, 0.0]
        assert abs(_cosine_similarity(a, b) + 1.0) < 1e-6

    def test_zero_vector_returns_zero(self):
        a = [0.0, 0.0]
        b = [1.0, 1.0]
        assert _cosine_similarity(a, b) == 0.0

    def test_similar_vectors(self):
        a = [1.0, 2.0, 3.0]
        b = [1.1, 2.1, 3.1]
        assert _cosine_similarity(a, b) > 0.99


class TestSemanticCache:
    def test_put_and_get_exact_match(self):
        cache = SemanticCache(similarity_threshold=0.99)
        embedding = [1.0, 0.0, 0.0]
        cache.put("What is RAG?", "RAG is...", [{"source": "doc"}], embedding)

        result = cache.get("What is RAG?", embedding)
        assert result is not None
        assert result.answer == "RAG is..."
        assert result.sources == [{"source": "doc"}]

    def test_get_miss_below_threshold(self):
        cache = SemanticCache(similarity_threshold=0.99)
        cache.put("What is RAG?", "RAG is...", [], [1.0, 0.0, 0.0])

        result = cache.get("Different question", [0.0, 1.0, 0.0])
        assert result is None

    def test_get_hit_above_threshold(self):
        cache = SemanticCache(similarity_threshold=0.95)
        cache.put("What is RAG?", "RAG is...", [], [1.0, 2.0, 3.0])

        result = cache.get("Similar query", [1.01, 2.01, 3.01])
        assert result is not None

    def test_max_size_eviction(self):
        cache = SemanticCache(max_size=2)
        cache.put("q1", "a1", [], [1.0, 0.0])
        cache.put("q2", "a2", [], [0.0, 1.0])
        cache.put("q3", "a3", [], [1.0, 1.0])
        assert cache.size == 2

    def test_ttl_expiry(self):
        cache = SemanticCache(ttl_seconds=0.1, similarity_threshold=0.99)
        embedding = [1.0, 0.0]
        cache.put("q1", "a1", [], embedding)

        time.sleep(0.15)
        result = cache.get("q1", embedding)
        assert result is None

    def test_clear(self):
        cache = SemanticCache()
        cache.put("q1", "a1", [], [1.0, 0.0])
        cache.put("q2", "a2", [], [0.0, 1.0])
        assert cache.size == 2

        cache.clear()
        assert cache.size == 0

    def test_stats(self):
        cache = SemanticCache(max_size=50, similarity_threshold=0.9, ttl_seconds=1800)
        cache.put("q1", "a1", [], [1.0, 0.0])

        stats = cache.stats()
        assert stats["size"] == 1
        assert stats["max_size"] == 50
        assert stats["similarity_threshold"] == 0.9
        assert stats["ttl_seconds"] == 1800

    def test_hit_count_increments(self):
        cache = SemanticCache(similarity_threshold=0.99)
        embedding = [1.0, 0.0, 0.0]
        cache.put("q1", "a1", [], embedding)

        cache.get("q1", embedding)
        cache.get("q1", embedding)
        result = cache.get("q1", embedding)
        assert result is not None
        assert result.hit_count == 3

    def test_no_ttl_expiry_when_disabled(self):
        cache = SemanticCache(ttl_seconds=0, similarity_threshold=0.99)
        embedding = [1.0, 0.0]
        cache.put("q1", "a1", [], embedding)

        time.sleep(0.1)
        result = cache.get("q1", embedding)
        assert result is not None
