"""Shared deterministic test environment."""

import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/paper_trading_test"
)
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-long-enough-for-hs256-123456")
