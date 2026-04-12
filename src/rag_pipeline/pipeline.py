from __future__ import annotations

import time
from pathlib import Path

import structlog
from langsmith import traceable

from rag_pipeline.config import Settings
from rag_pipeline.embedding.openai_embedder import OpenAIEmbedder
from rag_pipeline.generation.generator import AnswerGenerator
from rag_pipeline.ingestion.chunker import TokenChunker
from rag_pipeline.ingestion.document_loader import load_documents
from rag_pipeline.metrics import (
    CHAT_QUESTIONS_TOTAL,
    CHUNKS_CREATED,
    DOCUMENTS_INGESTED,
    RETRIEVAL_LATENCY,
)
from rag_pipeline.models import Answer, HealthStatus
from rag_pipeline.retrieval.retriever import Retriever
from rag_pipeline.vectorstore.milvus_store import MilvusStore

logger = structlog.stdlib.get_logger("rag_pipeline.pipeline")


class RagPipeline:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.embedder = OpenAIEmbedder(
            api_key=settings.openai_api_key, model=settings.embedding_model
        )
        self.store = MilvusStore(
            uri=settings.milvus_uri,
            token=settings.milvus_token,
            database=settings.milvus_database,
            collection_name=settings.milvus_collection,
            vector_dim=1536,
        )
        self.retriever = Retriever(embedder=self.embedder, store=self.store, top_k=settings.top_k)
        self.generator = AnswerGenerator(api_key=settings.openai_api_key, model=settings.chat_model)
        self.chunker: TokenChunker | None = None

    def _get_chunker(self) -> TokenChunker:
        if self.chunker is None:
            self.chunker = TokenChunker(
                model=self.settings.embedding_model,
                chunk_size_tokens=self.settings.chunk_size_tokens,
                chunk_overlap_tokens=self.settings.chunk_overlap_tokens,
            )
        return self.chunker

    @traceable(name="rag_ingest", run_type="chain")
    def ingest(self, path: str | Path) -> int:
        self.store.connect()
        self.store.ensure_collection()

        docs = load_documents(path)
        if not docs:
            logger.warning("ingest_empty", path=str(path))
            return 0
        chunks = self._get_chunker().split(docs)
        if not chunks:
            return 0
        logger.info("ingest_embedding", chunks=len(chunks))
        embeddings = self.embedder.embed_texts([c.text for c in chunks])
        count = self.store.upsert(chunks, embeddings)
        DOCUMENTS_INGESTED.inc()
        CHUNKS_CREATED.inc(count)
        logger.info("ingest_complete", path=str(path), chunks=count)
        return count

    @traceable(name="rag_ask", run_type="chain")
    def ask(self, question: str, doc_ids: list[str] | None = None) -> Answer:
        self.store.connect()
        self.store.ensure_collection()

        CHAT_QUESTIONS_TOTAL.inc()
        start = time.perf_counter()
        retrieved = self.retriever.retrieve(question, doc_ids=doc_ids)
        RETRIEVAL_LATENCY.observe(time.perf_counter() - start)
        logger.info("retrieval_done", retrieved=len(retrieved))
        return self.generator.generate(question, retrieved)

    def health(self) -> HealthStatus:
        ok, errors = self.settings.validate_basic()
        milvus = self.store.health()
        details = {
            "config_ok": ok,
            "config_errors": errors,
            "milvus": milvus,
            "embedding_model": self.settings.embedding_model,
            "chat_model": self.settings.chat_model,
            "collection": self.settings.milvus_collection,
        }
        return HealthStatus(ok=ok and bool(milvus.get("connected")), details=details)
