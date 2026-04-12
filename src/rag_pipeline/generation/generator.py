from __future__ import annotations

import os
import time

from langsmith import wrappers
from openai import OpenAI

from rag_pipeline.metrics import GENERATION_LATENCY, record_llm_usage
from rag_pipeline.models import Answer, RetrievedChunk

SYSTEM_PROMPT = """You are a RAG assistant. Answer only from provided context. If context is insufficient, say so.
Always include concise source references in your answer body using format [source: <file>, page: <n>]."""


class AnswerGenerator:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        client = OpenAI(api_key=api_key)
        # Wrap with LangSmith tracing if enabled
        if os.environ.get("LANGSMITH_TRACING", "").lower() == "true":
            client = wrappers.wrap_openai(client)
        self.client = client
        self.model = model

    def generate(self, question: str, retrieved_chunks: list[RetrievedChunk]) -> Answer:
        context = self._build_context(retrieved_chunks)

        user_prompt = (
            f"Question:\n{question}\n\n"
            f"Context:\n{context}\n\n"
            "Return a direct answer. Then add a 'Sources' section with bullet points."
        )

        start = time.perf_counter()
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
        )
        latency = time.perf_counter() - start
        GENERATION_LATENCY.observe(latency)

        usage = response.usage
        record_llm_usage(
            model=self.model,
            operation="chat",
            latency_seconds=latency,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
        )

        text = response.choices[0].message.content or "No answer generated."
        return Answer(question=question, answer=text, sources=retrieved_chunks)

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
