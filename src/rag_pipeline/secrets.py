"""Secrets management — pluggable backends for secret retrieval.

Supports three backends:
1. **env** (default) — reads from environment variables / .env file
2. **file** — reads from files (Docker secrets, Kubernetes mounted secrets)
3. **vault** — reads from HashiCorp Vault (requires hvac library)

The backend is selected via the ``SECRETS_BACKEND`` env var.

Usage in production:
- Docker Swarm/Compose: mount secrets to /run/secrets/, set SECRETS_BACKEND=file
- Kubernetes: mount secrets as files, set SECRETS_BACKEND=file
- HashiCorp Vault: set SECRETS_BACKEND=vault with VAULT_ADDR and VAULT_TOKEN
- Default (dev): just use .env file (SECRETS_BACKEND=env)
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from pathlib import Path

import structlog

logger = structlog.stdlib.get_logger("rag_pipeline.secrets")


class SecretsBackend(ABC):
    """Abstract base for secret retrieval."""

    @abstractmethod
    def get_secret(self, key: str, default: str = "") -> str:
        """Retrieve a secret by key name."""
        ...


class EnvSecretsBackend(SecretsBackend):
    """Read secrets from environment variables (default, for dev)."""

    def get_secret(self, key: str, default: str = "") -> str:
        return os.environ.get(key, default)


class FileSecretsBackend(SecretsBackend):
    """Read secrets from files (Docker secrets / Kubernetes volumes).

    Docker mounts secrets to ``/run/secrets/<secret_name>``.
    Kubernetes mounts to a configurable path.
    """

    def __init__(self, secrets_dir: str = "/run/secrets") -> None:
        self.secrets_dir = Path(secrets_dir)

    def get_secret(self, key: str, default: str = "") -> str:
        # Try the secret file first, then fall back to env var
        secret_file = self.secrets_dir / key.lower()
        if secret_file.exists():
            value = secret_file.read_text().strip()
            if value:
                logger.debug("secret_loaded_from_file", key=key)
                return value
        # Fall back to env var
        return os.environ.get(key, default)


class VaultSecretsBackend(SecretsBackend):
    """Read secrets from HashiCorp Vault.

    Requires ``hvac`` library (not included by default).
    Set VAULT_ADDR and VAULT_TOKEN env vars.
    """

    def __init__(
        self,
        vault_addr: str | None = None,
        vault_token: str | None = None,
        mount_point: str = "secret",
        path: str = "documind",
    ) -> None:
        self.vault_addr = vault_addr or os.environ.get("VAULT_ADDR", "http://127.0.0.1:8200")
        self.vault_token = vault_token or os.environ.get("VAULT_TOKEN", "")
        self.mount_point = mount_point
        self.path = path
        self._cache: dict[str, str] = {}
        self._loaded = False

    def _load_secrets(self) -> None:
        """Lazy-load all secrets from Vault on first access."""
        if self._loaded:
            return
        try:
            import hvac  # type: ignore[import-untyped]

            client = hvac.Client(url=self.vault_addr, token=self.vault_token)
            response = client.secrets.kv.v2.read_secret_version(
                path=self.path, mount_point=self.mount_point
            )
            self._cache = response["data"]["data"]
            logger.info("vault_secrets_loaded", path=self.path, count=len(self._cache))
        except ImportError:
            logger.error("vault_hvac_not_installed", hint="pip install hvac")
        except Exception as exc:
            logger.error("vault_load_failed", error=str(exc))
        self._loaded = True

    def get_secret(self, key: str, default: str = "") -> str:
        self._load_secrets()
        value = self._cache.get(key, "")
        if value:
            return value
        # Fall back to env var
        return os.environ.get(key, default)


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

_BACKENDS: dict[str, type[SecretsBackend]] = {
    "env": EnvSecretsBackend,
    "file": FileSecretsBackend,
    "vault": VaultSecretsBackend,
}


def get_secrets_backend() -> SecretsBackend:
    """Create a secrets backend based on SECRETS_BACKEND env var."""
    backend_name = os.environ.get("SECRETS_BACKEND", "env").lower()
    backend_class = _BACKENDS.get(backend_name)
    if not backend_class:
        logger.warning("unknown_secrets_backend", backend=backend_name, fallback="env")
        backend_class = EnvSecretsBackend
    logger.info("secrets_backend_initialized", backend=backend_name)
    return backend_class()
