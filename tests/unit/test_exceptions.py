"""Unit tests for custom exception hierarchy."""

from rag_pipeline.exceptions import (
    ConfigurationError,
    DocumentNotFoundError,
    IngestionError,
    RAGPipelineError,
    VectorStoreError,
)


class TestExceptionHierarchy:
    def test_base_is_exception(self):
        assert issubclass(RAGPipelineError, Exception)

    def test_all_inherit_from_base(self):
        for exc_cls in [
            ConfigurationError,
            DocumentNotFoundError,
            IngestionError,
            VectorStoreError,
        ]:
            assert issubclass(exc_cls, RAGPipelineError)

    def test_can_catch_with_base(self):
        """All custom exceptions should be catchable via RAGPipelineError."""
        for exc_cls in [
            ConfigurationError,
            DocumentNotFoundError,
            IngestionError,
            VectorStoreError,
        ]:
            try:
                raise exc_cls("test error")
            except RAGPipelineError as e:
                assert str(e) == "test error"

    def test_message_preserved(self):
        err = ConfigurationError("Missing API key")
        assert str(err) == "Missing API key"
