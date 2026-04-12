"""Custom exception hierarchy for the RAG pipeline."""

from __future__ import annotations


class RAGPipelineError(Exception):
    """Base exception for all pipeline errors."""


class ConfigurationError(RAGPipelineError):
    """Missing or invalid configuration."""


class DocumentNotFoundError(RAGPipelineError):
    """Document lookup failure."""


class IngestionError(RAGPipelineError):
    """Document processing / ingestion failure."""


class VectorStoreError(RAGPipelineError):
    """Milvus connection or query failure."""
