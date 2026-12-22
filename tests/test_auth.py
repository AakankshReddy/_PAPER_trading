"""Unit tests for password hashing and signed authentication tokens."""

from datetime import UTC, datetime

import jwt
from pwdlib import PasswordHash

from app.config import get_settings
from app.services.auth import create_access_token


def test_password_hash_verifies_only_the_original_password() -> None:
    hasher = PasswordHash.recommended()
    hashed_password = hasher.hash("a-safe-test-password")

    assert hasher.verify("a-safe-test-password", hashed_password)
    assert not hasher.verify("a-different-password", hashed_password)


def test_access_token_contains_user_subject_and_expiry() -> None:
    token = create_access_token(42)
    settings = get_settings()
    claims = jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
    )

    assert claims["sub"] == "42"
    assert claims["exp"] > datetime.now(UTC).timestamp()
