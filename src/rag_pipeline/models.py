from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class Chunk:
    chunk_id: str
    doc_id: str
    source: str
    page: int
    chunk_index: int
    text: str


@dataclass(slots=True)
class RetrievedChunk:
    chunk: Chunk
    score: float


@dataclass(slots=True)
class Answer:
    question: str
    answer: str
    sources: list[RetrievedChunk]


@dataclass(slots=True)
class HealthStatus:
    ok: bool
    details: dict[str, Any]
