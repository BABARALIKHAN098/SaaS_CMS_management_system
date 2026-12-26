import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

_password_hasher = PasswordHasher()
dummy_password_hash = _password_hasher.hash(
    "dummy-password-for-timing-equality-only"
)


@dataclass(frozen=True)
class CurrentContext:
    user_id: UUID
    tenant_id: UUID
    role: str
    student_id: UUID | None
    faculty_id: UUID | None = None


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerificationError, ValueError):
        return False


def create_access_token(
    *,
    user_id: UUID,
    tenant_id: UUID,
    role: str,
    secret: str,
    expires_delta: timedelta = timedelta(minutes=15),
    student_id: UUID | None = None,
) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "role": role,
        "jti": str(uuid4()),
        "iat": now,
        "exp": now + expires_delta,
    }
    if student_id is not None:
        claims["student_id"] = str(student_id)
    return jwt.encode(claims, secret, algorithm="HS256")


def verify_access_token(token: str, secret: str) -> dict:
    return jwt.decode(
        token,
        secret,
        algorithms=["HS256"],
        options={"require": ["sub", "tenant_id", "role", "jti", "exp", "iat"]},
    )


def create_refresh_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(48)
    return token, hash_refresh_token(token)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
