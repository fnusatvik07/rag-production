"""Semantic query cache — caches answers keyed by embedding similarity."""

from __future__ import annotations

import hashlib
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field

import structlog

logger = structlog.stdlib.get_logger("rag_pipeline.cache")


@dataclass
class CacheEntry:
    """A cached query result."""

    question: str
    answer: str
    sources: list[dict]
    embedding: list[float]
    created_at: float = field(default_factory=time.time)
    hit_count: int = 0


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(x * x for x in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    result: float = dot / (norm_a * norm_b)
    return result


class SemanticCache:
    """In-memory semantic cache for RAG query results.

    Caches answers keyed by embedding similarity. When a new query arrives,
    its embedding is compared against cached embeddings. If similarity exceeds
    the threshold, the cached answer is returned.

    Parameters
    ----------
    max_size:
        Maximum number of entries in the cache.
    similarity_threshold:
        Minimum cosine similarity to consider a cache hit (0.0 to 1.0).
    ttl_seconds:
        Time-to-live for cache entries in seconds. 0 = no expiry.
    """

    def __init__(
        self,
        max_size: int = 100,
        similarity_threshold: float = 0.95,
        ttl_seconds: float = 3600,
    ) -> None:
        self.max_size = max_size
        self.similarity_threshold = similarity_threshold
        self.ttl_seconds = ttl_seconds
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, question: str, embedding: list[float]) -> CacheEntry | None:
        """Look up a cached answer by semantic similarity.

        Returns the best-matching entry if similarity >= threshold, else None.
        """
        now = time.time()
        best_entry: CacheEntry | None = None
        best_score = 0.0

        with self._lock:
            expired_keys: list[str] = []
            for key, entry in self._cache.items():
                if self.ttl_seconds > 0 and (now - entry.created_at) > self.ttl_seconds:
                    expired_keys.append(key)
                    continue
                score = _cosine_similarity(embedding, entry.embedding)
                if score >= self.similarity_threshold and score > best_score:
                    best_score = score
                    best_entry = entry

            for key in expired_keys:
                del self._cache[key]

        if best_entry:
            best_entry.hit_count += 1
            logger.info(
                "cache_hit",
                question=question[:50],
                similarity=round(best_score, 4),
                hit_count=best_entry.hit_count,
            )
        return best_entry

    def put(
        self,
        question: str,
        answer: str,
        sources: list[dict],
        embedding: list[float],
    ) -> None:
        """Store a query result in the cache."""
        key = hashlib.sha256(question.encode()).hexdigest()[:16]
        entry = CacheEntry(
            question=question,
            answer=answer,
            sources=sources,
            embedding=embedding,
        )

        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                self._cache[key] = entry
            else:
                self._cache[key] = entry
                if len(self._cache) > self.max_size:
                    evicted_key, _ = self._cache.popitem(last=False)
                    logger.debug("cache_evicted", key=evicted_key)

    def clear(self) -> None:
        """Clear all cached entries."""
        with self._lock:
            self._cache.clear()

    @property
    def size(self) -> int:
        return len(self._cache)

    def stats(self) -> dict:
        """Return cache statistics."""
        with self._lock:
            total_hits = sum(e.hit_count for e in self._cache.values())
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "total_hits": total_hits,
                "similarity_threshold": self.similarity_threshold,
                "ttl_seconds": self.ttl_seconds,
            }
