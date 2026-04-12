from __future__ import annotations

from rag_pipeline.embedding.openai_embedder import OpenAIEmbedder
from rag_pipeline.models import RetrievedChunk
from rag_pipeline.vectorstore.milvus_store import MilvusStore


class Retriever:
    def __init__(self, embedder: OpenAIEmbedder, store: MilvusStore, top_k: int = 5) -> None:
        self.embedder = embedder
        self.store = store
        self.top_k = top_k

    def retrieve(self, question: str, doc_ids: list[str] | None = None) -> list[RetrievedChunk]:
        query_vector = self.embedder.embed_query(question)
        return self.store.search(query_embedding=query_vector, top_k=self.top_k, doc_ids=doc_ids)
