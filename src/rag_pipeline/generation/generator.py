from __future__ import annotations

import structlog

from rag_pipeline.llm.fallback import FallbackChain
from rag_pipeline.llm.provider import LLMProvider
from rag_pipeline.models import Answer, RetrievedChunk

logger = structlog.stdlib.get_logger("rag_pipeline.generation.generator")

SYSTEM_PROMPT = """You are a RAG assistant. Answer only from provided context. If context is insufficient, say so.
Always include concise source references in your answer body using format [source: <file>, page: <n>]."""


class AnswerGenerator:
    def __init__(
        self,
        fallback_chain: FallbackChain | None = None,
        providers: list[LLMProvider] | None = None,
        max_retries: int = 3,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
    ) -> None:
        if fallback_chain is not None:
            self.chain = fallback_chain
        elif providers:
            self.chain = FallbackChain(
                providers=providers,
                max_retries=max_retries,
                failure_threshold=failure_threshold,
                recovery_timeout=recovery_timeout,
            )
        else:
            raise ValueError("Either fallback_chain or providers must be provided")

    def generate(self, question: str, retrieved_chunks: list[RetrievedChunk]) -> Answer:
        context = self._build_context(retrieved_chunks)

        user_prompt = (
            f"Question:\n{question}\n\n"
            f"Context:\n{context}\n\n"
            "Return a direct answer. Then add a 'Sources' section with bullet points."
        )

        response = self.chain.chat(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.1,
        )

        logger.info(
            "generation_complete",
            provider=response.provider,
            model=response.model,
            latency=round(response.latency_seconds, 3),
        )

        return Answer(question=question, answer=response.text, sources=retrieved_chunks)

    @staticmethod
    def _build_context(retrieved_chunks: list[RetrievedChunk]) -> str:
        if not retrieved_chunks:
            return "No context found."

        blocks: list[str] = []
        for idx, item in enumerate(retrieved_chunks, start=1):
            c = item.chunk
            blocks.append(
                f"[{idx}] source={c.source} page={c.page} chunk={c.chunk_index} score={item.score:.4f}\n{c.text}"
            )
        return "\n\n".join(blocks)
