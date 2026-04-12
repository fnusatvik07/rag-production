"""LangSmith tracing integration for the RAG pipeline.

When enabled (``LANGSMITH_TRACING=true``), all LLM calls are automatically
traced and visible in the LangSmith dashboard:
- Embedding calls (model, tokens, latency)
- Chat completions (prompt, response, tokens, latency)
- Full pipeline traces (ingest, retrieval, generation)

The module sets the required environment variables from pydantic Settings
and provides a ``configure_tracing()`` function called at app startup.
"""

from __future__ import annotations

import os

import structlog

from rag_pipeline.config import Settings

logger = structlog.stdlib.get_logger("rag_pipeline.tracing")


def configure_tracing(settings: Settings) -> bool:
    """Set up LangSmith tracing from application settings.

    LangChain/LangSmith reads tracing config from environment variables.
    This function bridges our pydantic Settings to those env vars.

    Returns True if tracing was enabled, False otherwise.
    """
    if not settings.langsmith_tracing or not settings.langsmith_api_key:
        os.environ["LANGSMITH_TRACING"] = "false"
        logger.info("tracing_disabled", reason="LANGSMITH_TRACING=false or no API key")
        return False

    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project

    logger.info(
        "tracing_enabled",
        endpoint=settings.langsmith_endpoint,
        project=settings.langsmith_project,
    )
    return True
