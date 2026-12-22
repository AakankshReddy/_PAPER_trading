"""API integration tests using a migrated PostgreSQL database."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database import get_db
from app.main import app
from app.models import Alert, PortfolioSnapshot, Trade, User
from app.services.prices import Quote


def test_auth_trading_portfolio_alert_and_backtest_routes(
    postgres_session_factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    email = f"paper-{uuid4().hex}@example.com"

    def override_get_db():
        with postgres_session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(
        "app.routers.trades.get_latest_quote",
        lambda symbol: Quote("TCS", Decimal("600.00"), datetime.now(UTC)),
    )
    try:
        with TestClient(app) as client:
            registration = client.post(
                "/auth/register",
                json={
                    "display_name": "Route Test",
                    "email": email,
                    "password": "valid-test-password",
                },
            )
            assert registration.status_code == 201, registration.text
            assert registration.json()["cash"] == "100000.00"

            login = client.post(
                "/auth/login",
                json={"email": email, "password": "valid-test-password"},
            )
            assert login.status_code == 200
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            assert client.get("/auth/me", headers=headers).status_code == 200
            portfolio = client.get("/portfolio", headers=headers)
            assert portfolio.status_code == 200
            assert portfolio.json()["equity"] == "100000.00"

            key = str(uuid4())
            trade = client.post(
                "/trades",
                headers={**headers, "Idempotency-Key": key},
                json={"symbol": "TCS", "side": "BUY", "quantity": 1},
            )
            assert trade.status_code == 201
            replay = client.post(
                "/trades",
                headers={**headers, "Idempotency-Key": key},
                json={"symbol": "TCS", "side": "BUY", "quantity": 1},
            )
            assert replay.status_code == 201
            assert replay.json()["id"] == trade.json()["id"]
            assert replay.json()["replayed"] is True

            alert = client.post(
                "/alerts",
                headers=headers,
                json={"symbol": "TCS", "condition": "ABOVE", "target_price": "700.00"},
            )
            assert alert.status_code == 201
            assert len(client.get("/alerts", headers=headers).json()) == 1
            assert (
                client.delete(
                    f"/alerts/{alert.json()['id']}", headers=headers
                ).status_code
                == 204
            )

            backtest = client.post(
                "/backtest",
                json={
                    "symbol": "TCS",
                    "start_date": "2026-01-01",
                    "end_date": "2026-02-01",
                    "short_window": 5,
                    "long_window": 20,
                },
            )
            assert backtest.status_code == 401
    finally:
        app.dependency_overrides.clear()
        with postgres_session_factory() as db:
            user = db.query(User).filter_by(email=email).one_or_none()
            if user is not None:
                db.execute(
                    delete(PortfolioSnapshot).where(
                        PortfolioSnapshot.user_id == user.id
                    )
                )
                db.execute(delete(Alert).where(Alert.user_id == user.id))
                db.execute(delete(Trade).where(Trade.user_id == user.id))
                db.delete(user)
                db.commit()
