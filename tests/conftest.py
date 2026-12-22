"""Shared deterministic test environment."""

import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/paper_trading_test"
)
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-long-enough-for-hs256-123456")


@pytest.fixture
def postgres_session_factory():
    """Yield a factory connected to the migrated PostgreSQL integration DB."""
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set TEST_DATABASE_URL to a migrated PostgreSQL test database")
    engine = create_engine(database_url, pool_pre_ping=True)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()
