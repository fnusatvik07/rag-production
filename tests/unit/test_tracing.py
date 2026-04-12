"""Unit tests for LangSmith tracing configuration."""

import os

from rag_pipeline.config import Settings
from rag_pipeline.tracing import configure_tracing


class TestConfigureTracing:
    def test_disabled_when_flag_false(self, monkeypatch):
        """Tracing should be disabled when langsmith_tracing=False."""
        settings = Settings.from_env()
        monkeypatch.setattr(settings, "langsmith_tracing", False)
        monkeypatch.setattr(settings, "langsmith_api_key", "test-key")  # nosec B106
        result = configure_tracing(settings)
        assert result is False
        assert os.environ.get("LANGSMITH_TRACING") == "false"

    def test_disabled_when_no_api_key(self, monkeypatch):
        """Tracing should be disabled when no API key is set."""
        settings = Settings.from_env()
        monkeypatch.setattr(settings, "langsmith_tracing", True)
        monkeypatch.setattr(settings, "langsmith_api_key", "")
        result = configure_tracing(settings)
        assert result is False

    def test_enabled_with_key_and_flag(self, monkeypatch):
        """Tracing should be enabled when both flag and key are set."""
        settings = Settings.from_env()
        monkeypatch.setattr(settings, "langsmith_tracing", True)
        monkeypatch.setattr(settings, "langsmith_api_key", "lsv2_test_key")  # nosec B106
        monkeypatch.setattr(settings, "langsmith_project", "test-project")
        monkeypatch.setattr(settings, "langsmith_endpoint", "https://api.smith.langchain.com")

        result = configure_tracing(settings)

        assert result is True
        assert os.environ.get("LANGSMITH_TRACING") == "true"
        assert os.environ.get("LANGSMITH_API_KEY") == "lsv2_test_key"
        assert os.environ.get("LANGSMITH_PROJECT") == "test-project"

        # Clean up
        monkeypatch.delenv("LANGSMITH_TRACING", raising=False)
        monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
        monkeypatch.delenv("LANGSMITH_PROJECT", raising=False)
        monkeypatch.delenv("LANGSMITH_ENDPOINT", raising=False)

    def test_sets_endpoint(self, monkeypatch):
        settings = Settings.from_env()
        monkeypatch.setattr(settings, "langsmith_tracing", True)
        monkeypatch.setattr(settings, "langsmith_api_key", "lsv2_test_key")  # nosec B106
        monkeypatch.setattr(settings, "langsmith_endpoint", "https://custom.endpoint.com")

        configure_tracing(settings)
        assert os.environ.get("LANGSMITH_ENDPOINT") == "https://custom.endpoint.com"

        monkeypatch.delenv("LANGSMITH_TRACING", raising=False)
        monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
        monkeypatch.delenv("LANGSMITH_ENDPOINT", raising=False)
        monkeypatch.delenv("LANGSMITH_PROJECT", raising=False)


class TestTracingConfig:
    def test_langsmith_settings_exist(self):
        """Settings should expose LangSmith config fields."""
        settings = Settings.from_env()
        assert hasattr(settings, "langsmith_tracing")
        assert hasattr(settings, "langsmith_api_key")
        assert hasattr(settings, "langsmith_endpoint")
        assert hasattr(settings, "langsmith_project")
