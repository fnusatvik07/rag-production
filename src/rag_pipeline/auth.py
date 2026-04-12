"""Authentication and authorization module.

Supports two auth modes:
1. API key authentication (simple, for service-to-service calls)
2. JWT token authentication (for user-facing applications)

Role-based access control:
- admin: full access (upload, delete, chat, manage users)
- user: read + chat access (list docs, chat, suggestions)
- readonly: read-only access (list docs, health)
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Annotated

import bcrypt
from fastapi import Depends, HTTPException, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

from rag_pipeline.config import Settings

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class Role(str, Enum):
    admin = "admin"
    user = "user"
    readonly = "readonly"


class TokenData(BaseModel):
    sub: str
    role: Role
    exp: datetime | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserCreate(BaseModel):
    username: str
    password: str
    role: Role = Role.user


class UserInfo(BaseModel):
    username: str
    role: Role


# ---------------------------------------------------------------------------
# Security schemes
# ---------------------------------------------------------------------------

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
bearer_scheme = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# Password hashing (bcrypt directly)
# ---------------------------------------------------------------------------


def hash_password(password: str) -> str:
    result: str = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    return result


def verify_password(password: str, hashed: str) -> bool:
    result: bool = bcrypt.checkpw(password.encode(), hashed.encode())
    return result


# ---------------------------------------------------------------------------
# In-memory user store (for demo — replace with DB in production)
# ---------------------------------------------------------------------------

_users: dict[str, dict] = {}


def _ensure_default_users() -> None:
    """Seed default admin user if store is empty."""
    if not _users:
        _users["admin"] = {
            "username": "admin",
            "hashed_password": hash_password("admin123"),
            "role": Role.admin,
        }


def create_user(username: str, password: str, role: Role) -> UserInfo:
    """Create a new user (admin-only operation)."""
    if username in _users:
        raise HTTPException(409, f"User '{username}' already exists")
    _users[username] = {
        "username": username,
        "hashed_password": hash_password(password),
        "role": role,
    }
    return UserInfo(username=username, role=role)


def authenticate_user(username: str, password: str) -> dict | None:
    """Verify username/password. Returns user dict or None."""
    _ensure_default_users()
    user = _users.get(username)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    return user


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------


def _get_settings() -> Settings:
    return Settings.from_env()


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT token."""
    settings = _get_settings()
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.jwt_expiry_minutes)
    )
    to_encode["exp"] = expire
    token: str = jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token


def decode_token(token: str) -> TokenData:
    """Decode and validate a JWT token."""
    settings = _get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        username: str = payload.get("sub", "")
        role: str = payload.get("role", "user")
        if not username:
            raise HTTPException(401, "Invalid token: missing subject")
        return TokenData(sub=username, role=Role(role))
    except JWTError as exc:
        raise HTTPException(401, f"Invalid token: {exc}")


# ---------------------------------------------------------------------------
# Dependency: get current user from API key OR JWT
# ---------------------------------------------------------------------------


async def get_current_user(
    api_key: Annotated[str | None, Security(api_key_header)] = None,
    bearer: Annotated[HTTPAuthorizationCredentials | None, Security(bearer_scheme)] = None,
) -> TokenData:
    """Extract the authenticated user from either API key or JWT bearer token.

    Priority: API key > JWT bearer token.
    If neither is provided, raises 401.
    """
    settings = _get_settings()

    # 1. Check API key
    if api_key:
        if not settings.api_keys:
            raise HTTPException(401, "API key authentication not configured")
        for key_entry in settings.api_keys:
            # Format: "key:role" or just "key" (defaults to admin)
            parts = key_entry.split(":", 1)
            key_value = parts[0]
            key_role = Role(parts[1]) if len(parts) > 1 else Role.admin
            if api_key == key_value:
                return TokenData(sub="api-key-user", role=key_role)
        raise HTTPException(401, "Invalid API key")

    # 2. Check JWT bearer token
    if bearer:
        return decode_token(bearer.credentials)

    raise HTTPException(401, "Authentication required. Provide X-API-Key header or Bearer token.")


# ---------------------------------------------------------------------------
# Role-based access control dependencies
# ---------------------------------------------------------------------------


def require_role(*allowed_roles: Role):
    """FastAPI dependency that checks the user has one of the allowed roles."""

    async def _check_role(
        current_user: Annotated[TokenData, Depends(get_current_user)],
    ) -> TokenData:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                403,
                f"Insufficient permissions. Required: {[r.value for r in allowed_roles]}, "
                f"your role: {current_user.role.value}",
            )
        return current_user

    return _check_role


# Convenience dependencies
require_admin = require_role(Role.admin)
require_user = require_role(Role.admin, Role.user)
require_any = require_role(Role.admin, Role.user, Role.readonly)
