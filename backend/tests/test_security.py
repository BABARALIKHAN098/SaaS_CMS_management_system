from datetime import timedelta
from uuid import uuid4

import jwt
import pytest

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_access_token,
    verify_password,
)


def test_password_hash_and_verify():
    password_hash = hash_password("throwaway-password")

    assert password_hash != "throwaway-password"
    assert verify_password("throwaway-password", password_hash)
    assert not verify_password("wrong-password", password_hash)
    assert not verify_password("wrong-password", "not-an-argon2-hash")


def test_access_token_creation_and_wrong_tampered_or_wrong_key_tokens():
    user_id = uuid4()
    tenant_id = uuid4()
    token = create_access_token(
        user_id=user_id,
        tenant_id=tenant_id,
        role="student",
        secret="test-signing-key",
    )

    claims = verify_access_token(token, "test-signing-key")
    assert claims["sub"] == str(user_id)
    assert claims["tenant_id"] == str(tenant_id)
    assert claims["role"] == "student"
    assert claims["jti"]

    with pytest.raises(jwt.InvalidTokenError):
        verify_access_token(token[:-1] + ("x" if token[-1] != "x" else "y"), "test-signing-key")
    with pytest.raises(jwt.InvalidTokenError):
        verify_access_token(token, "different-signing-key")


def test_access_token_expiry():
    token = create_access_token(
        user_id=uuid4(),
        tenant_id=uuid4(),
        role="student",
        secret="test-signing-key",
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        verify_access_token(token, "test-signing-key")


def test_refresh_token_is_long_and_has_only_hash_usage():
    token, token_hash = create_refresh_token()

    assert len(token) >= 43
    assert len(token_hash) == 64
    assert token not in token_hash
