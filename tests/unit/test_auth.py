"""Unit tests for authentication and authorization."""

from rag_pipeline.auth import (
    Role,
    TokenData,
    _users,
    authenticate_user,
    create_access_token,
    create_user,
    decode_token,
    hash_password,
    verify_password,
)


class TestRoles:
    def test_role_values(self):
        assert Role.admin.value == "admin"
        assert Role.user.value == "user"
        assert Role.readonly.value == "readonly"

    def test_role_from_string(self):
        assert Role("admin") == Role.admin
        assert Role("user") == Role.user


class TestPasswordHashing:
    def test_hash_and_verify(self):
        hashed = hash_password("mypassword")
        assert verify_password("mypassword", hashed)
        assert not verify_password("wrongpassword", hashed)


class TestJWT:
    def test_create_and_decode_token(self):
        token = create_access_token({"sub": "testuser", "role": "admin"})
        data = decode_token(token)
        assert data.sub == "testuser"
        assert data.role == Role.admin

    def test_decode_token_with_user_role(self):
        token = create_access_token({"sub": "bob", "role": "user"})
        data = decode_token(token)
        assert data.sub == "bob"
        assert data.role == Role.user

    def test_token_data_model(self):
        td = TokenData(sub="alice", role=Role.readonly)
        assert td.sub == "alice"
        assert td.role == Role.readonly


class TestUserManagement:
    def setup_method(self):
        _users.clear()

    def test_create_user(self):
        info = create_user("newuser", "pass123", Role.user)
        assert info.username == "newuser"
        assert info.role == Role.user

    def test_authenticate_user_success(self):
        create_user("authtest", "secret", Role.admin)
        user = authenticate_user("authtest", "secret")
        assert user is not None
        assert user["username"] == "authtest"

    def test_authenticate_user_wrong_password(self):
        create_user("authtest2", "secret", Role.user)
        user = authenticate_user("authtest2", "wrong")
        assert user is None

    def test_authenticate_nonexistent_user(self):
        user = authenticate_user("nobody", "anything")
        assert user is None

    def test_default_admin_seeded(self):
        """When store is empty and authenticate is called, admin user is seeded."""
        user = authenticate_user("admin", "admin123")
        assert user is not None
        assert user["role"] == Role.admin
