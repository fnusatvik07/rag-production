from __future__ import annotations

import hashlib

import tiktoken

from rag_pipeline.models import Chunk


class TokenChunker:
    def __init__(
        self, model: str, chunk_size_tokens: int = 500, chunk_overlap_tokens: int = 80
    ) -> None:
        self.chunk_size_tokens = chunk_size_tokens
        self.chunk_overlap_tokens = chunk_overlap_tokens
        try:
            self.encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            self.encoding = tiktoken.get_encoding("cl100k_base")

    def split(self, docs: list[dict]) -> list[Chunk]:
        chunks: list[Chunk] = []

        for doc in docs:
            token_ids = self.encoding.encode(doc["text"])
            start = 0
            chunk_index = 0

            while start < len(token_ids):
                end = min(start + self.chunk_size_tokens, len(token_ids))
                chunk_tokens = token_ids[start:end]
                chunk_text = self.encoding.decode(chunk_tokens).strip()

                if chunk_text:
                    chunk_id = self._chunk_id(doc["doc_id"], doc["page"], chunk_index, chunk_text)
                    chunks.append(
                        Chunk(
                            chunk_id=chunk_id,
                            doc_id=doc["doc_id"],
                            source=doc["source"],
                            page=doc["page"],
                            chunk_index=chunk_index,
                            text=chunk_text,
                        )
                    )

                if end >= len(token_ids):
                    break

                start = end - self.chunk_overlap_tokens
                chunk_index += 1

        return chunks

    @staticmethod
    def _chunk_id(doc_id: str, page: int, chunk_index: int, text: str) -> str:
        digest = hashlib.sha1(text.encode("utf-8"), usedforsecurity=False).hexdigest()[:10]
        return f"{doc_id}-p{page}-c{chunk_index}-{digest}"
