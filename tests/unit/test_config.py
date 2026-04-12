"""Unit tests for config module — real .env, no mocks."""

from rag_pipeline.config import Environment, Settings


class TestEnvironmentEnum:
    def test_dev_value(self):
        assert Environment.dev.value == "dev"

    def test_all_values(self):
        assert set(e.value for e in Environment) == {"dev", "qa", "staging", "prod"}

    def test_from_string(self):
        assert Environment("qa") == Environment.qa


class TestSettings:
    def test_from_env_loads(self):
        """Settings.from_env() should load from .env without error."""
        s = Settings.from_env()
        assert isinstance(s, Settings)

    def test_defaults(self):
        """Default values should be set correctly."""
        s = Settings.from_env()
        assert s.embedding_model == "text-embedding-ada-002"
        assert s.chat_model == "gpt-4o-mini"
        assert s.milvus_database == "default"
        assert s.milvus_collection == "rag_chunks"
        assert s.chunk_size_tokens == 500
        assert s.chunk_overlap_tokens == 80
        assert s.top_k == 5

    def test_app_env_is_dev(self):
        """Local .env should default to dev environment."""
        s = Settings.from_env()
        assert s.app_env == Environment.dev

    def test_validate_basic_passes_with_real_env(self):
        """With real .env keys, validation should pass."""
        s = Settings.from_env()
        ok, errors = s.validate_basic()
        assert ok is True
        assert errors == []

    def test_validate_basic_fails_missing_keys(self):
        """Missing required keys should fail validation."""
        s = Settings(openai_api_key="", milvus_uri="", milvus_token="")
        ok, errors = s.validate_basic()
        assert ok is False
        assert "Missing OPENAI_API_KEY" in errors
        assert "Missing MILVUS_URI" in errors

    def test_validate_basic_fails_overlap_gte_size(self):
        """Overlap >= chunk size should fail."""
        s = Settings.from_env()
        s.chunk_overlap_tokens = 500
        s.chunk_size_tokens = 500
        ok, errors = s.validate_basic()
        assert "CHUNK_OVERLAP_TOKENS must be less than CHUNK_SIZE_TOKENS" in errors
