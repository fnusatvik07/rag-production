"""Unit tests for secrets management backends."""

from rag_pipeline.secrets import (
    EnvSecretsBackend,
    FileSecretsBackend,
    VaultSecretsBackend,
    get_secrets_backend,
)


class TestEnvSecretsBackend:
    def test_reads_env_var(self, monkeypatch):
        monkeypatch.setenv("TEST_SECRET", "my-secret-value")
        backend = EnvSecretsBackend()
        assert backend.get_secret("TEST_SECRET") == "my-secret-value"

    def test_returns_default_when_missing(self):
        backend = EnvSecretsBackend()
        assert backend.get_secret("NONEXISTENT_SECRET_XYZ", "fallback") == "fallback"

    def test_returns_empty_string_default(self):
        backend = EnvSecretsBackend()
        assert backend.get_secret("NONEXISTENT_SECRET_XYZ") == ""


class TestFileSecretsBackend:
    def test_reads_from_file(self, tmp_path):
        secret_file = tmp_path / "my_secret"
        secret_file.write_text("file-secret-value\n")
        backend = FileSecretsBackend(secrets_dir=str(tmp_path))
        assert backend.get_secret("MY_SECRET") == "file-secret-value"

    def test_falls_back_to_env(self, tmp_path, monkeypatch):
        """When file doesn't exist, falls back to env var."""
        monkeypatch.setenv("MISSING_FILE_SECRET", "env-value")
        backend = FileSecretsBackend(secrets_dir=str(tmp_path))
        assert backend.get_secret("MISSING_FILE_SECRET") == "env-value"

    def test_returns_default_when_both_missing(self, tmp_path):
        backend = FileSecretsBackend(secrets_dir=str(tmp_path))
        assert backend.get_secret("TOTALLY_MISSING", "default") == "default"

    def test_strips_whitespace(self, tmp_path):
        secret_file = tmp_path / "whitespace_secret"
        secret_file.write_text("  trimmed  \n")
        backend = FileSecretsBackend(secrets_dir=str(tmp_path))
        assert backend.get_secret("WHITESPACE_SECRET") == "trimmed"

    def test_file_takes_precedence_over_env(self, tmp_path, monkeypatch):
        monkeypatch.setenv("PRIORITY_SECRET", "env-value")
        secret_file = tmp_path / "priority_secret"
        secret_file.write_text("file-value")
        backend = FileSecretsBackend(secrets_dir=str(tmp_path))
        assert backend.get_secret("PRIORITY_SECRET") == "file-value"

    def test_empty_file_falls_back(self, tmp_path, monkeypatch):
        """Empty secret file should fall back to env var."""
        monkeypatch.setenv("EMPTY_FILE_SECRET", "env-value")
        secret_file = tmp_path / "empty_file_secret"
        secret_file.write_text("")
        backend = FileSecretsBackend(secrets_dir=str(tmp_path))
        assert backend.get_secret("EMPTY_FILE_SECRET") == "env-value"


class TestVaultSecretsBackend:
    def test_falls_back_to_env_without_hvac(self, monkeypatch):
        """Without hvac library, should fall back to env vars."""
        monkeypatch.setenv("VAULT_SECRET", "env-fallback")
        backend = VaultSecretsBackend()
        assert backend.get_secret("VAULT_SECRET") == "env-fallback"

    def test_returns_default_when_all_missing(self):
        backend = VaultSecretsBackend()
        assert backend.get_secret("NONEXISTENT_VAULT_KEY", "default") == "default"


class TestGetSecretsBackend:
    def test_default_is_env(self, monkeypatch):
        monkeypatch.delenv("SECRETS_BACKEND", raising=False)
        backend = get_secrets_backend()
        assert isinstance(backend, EnvSecretsBackend)

    def test_file_backend(self, monkeypatch):
        monkeypatch.setenv("SECRETS_BACKEND", "file")
        backend = get_secrets_backend()
        assert isinstance(backend, FileSecretsBackend)

    def test_vault_backend(self, monkeypatch):
        monkeypatch.setenv("SECRETS_BACKEND", "vault")
        backend = get_secrets_backend()
        assert isinstance(backend, VaultSecretsBackend)

    def test_unknown_falls_back_to_env(self, monkeypatch):
        monkeypatch.setenv("SECRETS_BACKEND", "unknown")
        backend = get_secrets_backend()
        assert isinstance(backend, EnvSecretsBackend)

    def test_case_insensitive(self, monkeypatch):
        monkeypatch.setenv("SECRETS_BACKEND", "FILE")
        backend = get_secrets_backend()
        assert isinstance(backend, FileSecretsBackend)


class TestSettingsLoadSecrets:
    def test_load_secrets_from_file_backend(self, tmp_path, monkeypatch):
        """Settings.load_secrets() should override fields from file backend."""
        monkeypatch.setenv("SECRETS_BACKEND", "file")
        # Write a secret file
        secret_file = tmp_path / "openai_api_key"
        secret_file.write_text("sk-from-file")

        from rag_pipeline.config import Settings
        from rag_pipeline.secrets import FileSecretsBackend

        settings = Settings.from_env()
        # Monkeypatch the backend to use our tmp_path
        monkeypatch.setattr(
            "rag_pipeline.secrets.get_secrets_backend",
            lambda: FileSecretsBackend(secrets_dir=str(tmp_path)),
        )
        settings.load_secrets()
        assert settings.openai_api_key == "sk-from-file"  # pragma: allowlist secret
