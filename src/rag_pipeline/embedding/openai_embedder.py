from __future__ import annotations

import time

from openai import OpenAI

from rag_pipeline.metrics import record_llm_usage


class OpenAIEmbedder:
    def __init__(self, api_key: str, model: str = "text-embedding-ada-002") -> None:
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        start = time.perf_counter()
        response = self.client.embeddings.create(model=self.model, input=texts)
        latency = time.perf_counter() - start
        record_llm_usage(
            model=self.model,
            operation="embedding",
            latency_seconds=latency,
            prompt_tokens=response.usage.total_tokens,
        )
        return [item.embedding for item in response.data]

    def embed_query(self, text: str) -> list[float]:
        start = time.perf_counter()
        response = self.client.embeddings.create(model=self.model, input=[text])
        latency = time.perf_counter() - start
        record_llm_usage(
            model=self.model,
            operation="embedding",
            latency_seconds=latency,
            prompt_tokens=response.usage.total_tokens,
        )
        result: list[float] = response.data[0].embedding
        return result
