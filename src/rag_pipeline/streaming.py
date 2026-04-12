"""SSE streaming support for chat responses."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Generator

import structlog
from langsmith import wrappers

from rag_pipeline.metrics import GENERATION_LATENCY, record_llm_usage

logger = structlog.stdlib.get_logger("rag_pipeline.streaming")


def stream_openai_chat(
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.1,
) -> Generator[str, None, None]:
    """Stream an OpenAI chat completion as SSE events.

    Yields SSE-formatted lines:
      data: {"token": "partial text"}
      data: {"done": true, "model": "...", "provider": "openai"}
    """
    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    if os.environ.get("LANGSMITH_TRACING", "").lower() == "true":
        client = wrappers.wrap_openai(client)

    start = time.perf_counter()
    stream = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        stream=True,
    )

    full_text = ""
    for chunk in stream:
        delta = chunk.choices[0].delta if chunk.choices else None
        if delta and delta.content:
            token = delta.content
            full_text += token
            yield f"data: {json.dumps({'token': token})}\n\n"

    latency = time.perf_counter() - start
    GENERATION_LATENCY.observe(latency)

    # Estimate tokens (streaming doesn't always return usage)
    prompt_tokens = len(system_prompt.split()) + len(user_prompt.split())
    completion_tokens = len(full_text.split())
    record_llm_usage(
        model=model,
        operation="chat_stream",
        latency_seconds=latency,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )

    yield f"data: {json.dumps({'done': True, 'model': model, 'provider': 'openai'})}\n\n"
    logger.info(
        "stream_complete",
        model=model,
        latency=round(latency, 3),
        tokens=len(full_text.split()),
    )
