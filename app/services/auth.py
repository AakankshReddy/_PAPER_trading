"""Authentication and user account operations."""

from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User
from app.schemas import RegisterRequest

password_hash = PasswordHash.recommended()


class EmailAlreadyRegisteredError(Exception):
    """Raised when an account already uses the requested email address."""


def register_user(db: Session, request: RegisterRequest) -> User:
    """Create a user with an Argon2 password hash and initial virtual cash."""
    settings = get_settings()
    normalized_email = str(request.email).strip().lower()
    user = User(
        display_name=request.display_name.strip(),
        email=normalized_email,
        password_hash=password_hash.hash(request.password),
        initial_cash=settings.initial_cash,
        cash=settings.initial_cash,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing_user = db.scalar(select(User.id).where(User.email == normalized_email))
        if existing_user is not None:
            raise EmailAlreadyRegisteredError from exc
        raise
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    """Return the matching user or None without exposing which field failed."""
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not password_hash.verify(password, user.password_hash):
        return None
    return user


def create_access_token(user_id: int) -> str:
    """Create a signed JWT with a numeric user subject and expiry."""
    settings = get_settings()
    issued_at = datetime.now(UTC)
    expires_at = issued_at + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode(
        {"sub": str(user_id), "iat": issued_at, "exp": expires_at},
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
