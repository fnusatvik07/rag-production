from __future__ import annotations

import json
from typing import Any

from pymilvus import DataType, MilvusClient

from rag_pipeline.models import Chunk, RetrievedChunk


class MilvusStore:
    def __init__(
        self,
        uri: str,
        token: str,
        collection_name: str,
        database: str = "default",
        vector_dim: int = 1536,
    ) -> None:
        self.uri = uri
        self.token = token
        self.collection_name = collection_name
        self.database = database
        self.vector_dim = vector_dim
        self._client: MilvusClient | None = None

    def connect(self) -> None:
        if self._client is not None:
            return
        self._client = MilvusClient(uri=self.uri, token=self.token)

    def ensure_collection(self) -> None:
        if self._client is None:
            raise RuntimeError("Not connected. Call connect() first.")
        if self._client.has_collection(self.collection_name):  # type: ignore[union-attr]
            return

        schema = self._client.create_schema()
        schema.add_field("chunk_id", DataType.VARCHAR, max_length=128, is_primary=True)
        schema.add_field("doc_id", DataType.VARCHAR, max_length=64)
        schema.add_field("source", DataType.VARCHAR, max_length=256)
        schema.add_field("page", DataType.INT64)
        schema.add_field("chunk_index", DataType.INT64)
        schema.add_field("text", DataType.VARCHAR, max_length=65535)
        schema.add_field("embedding", DataType.FLOAT_VECTOR, dim=self.vector_dim)

        index_params = self._client.prepare_index_params()
        index_params.add_index(
            field_name="embedding",
            metric_type="COSINE",
            index_type="AUTOINDEX",
        )

        self._client.create_collection(
            collection_name=self.collection_name,
            schema=schema,
            index_params=index_params,
        )

    def upsert(self, chunks: list[Chunk], embeddings: list[list[float]]) -> int:
        if self._client is None:
            raise RuntimeError("Not connected. Call connect() first.")
        if len(chunks) != len(embeddings):
            raise ValueError("Chunks and embeddings length mismatch")

        data = [
            {
                "chunk_id": c.chunk_id,
                "doc_id": c.doc_id,
                "source": c.source,
                "page": c.page,
                "chunk_index": c.chunk_index,
                "text": c.text,
                "embedding": emb,
            }
            for c, emb in zip(chunks, embeddings)
        ]

        self._client.upsert(collection_name=self.collection_name, data=data)
        return len(data)

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        doc_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        if self._client is None:
            raise RuntimeError("Not connected. Call connect() first.")
        if doc_ids is not None and len(doc_ids) == 0:
            return []

        search_kwargs: dict[str, Any] = {
            "collection_name": self.collection_name,
            "data": [query_embedding],
            "limit": top_k,
            "output_fields": ["doc_id", "source", "page", "chunk_index", "text"],
        }
        if doc_ids:
            quoted = ", ".join(json.dumps(doc_id) for doc_id in doc_ids)
            search_kwargs["filter"] = f"doc_id in [{quoted}]"

        results = self._client.search(**search_kwargs)

        retrieved: list[RetrievedChunk] = []
        for hit in results[0]:
            entity = hit["entity"]
            chunk = Chunk(
                chunk_id=hit["chunk_id"],
                doc_id=entity["doc_id"],
                source=entity["source"],
                page=int(entity["page"]),
                chunk_index=int(entity["chunk_index"]),
                text=entity["text"],
            )
            retrieved.append(RetrievedChunk(chunk=chunk, score=float(hit["distance"])))

        return retrieved

    def health(self) -> dict[str, Any]:
        try:
            self.connect()
            exists = self._client.has_collection(self.collection_name)  # type: ignore[union-attr]
            return {
                "connected": True,
                "collection": self.collection_name,
                "collection_exists": exists,
            }
        except Exception as exc:
            return {"connected": False, "error": str(exc)}
