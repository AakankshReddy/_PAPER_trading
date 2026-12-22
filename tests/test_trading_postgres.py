"""PostgreSQL-backed transaction, idempotency, and concurrency tests."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import delete, func, select

from app.models import Alert, Holding, PortfolioSnapshot, Trade, User
from app.schemas import TradeRequest, TradeSide
from app.services.prices import Quote
from app.services.trading import InsufficientCashError, TradeResult, execute_trade


@pytest.fixture
def funded_user(postgres_session_factory):
    email = f"{uuid4().hex}@example.test"
    with postgres_session_factory() as db:
        user = User(
            display_name="Concurrency Test",
            email=email,
            password_hash="not-used-by-this-test",
            initial_cash=Decimal("1000.00"),
            cash=Decimal("1000.00"),
        )
        db.add(user)
        db.commit()
        user_id = user.id
    yield user_id
    with postgres_session_factory() as db:
        db.execute(
            delete(PortfolioSnapshot).where(PortfolioSnapshot.user_id == user_id)
        )
        db.execute(delete(Alert).where(Alert.user_id == user_id))
        db.execute(delete(Trade).where(Trade.user_id == user_id))
        db.execute(delete(Holding).where(Holding.user_id == user_id))
        db.execute(delete(User).where(User.id == user_id))
        db.commit()


def _trade_request() -> TradeRequest:
    return TradeRequest(symbol="TCS", side=TradeSide.BUY, quantity=1)


def _quote() -> Quote:
    return Quote(symbol="TCS", price=Decimal("600.00"), observed_at=datetime.now(UTC))


def test_insufficient_cash_rolls_back_all_trade_changes(
    postgres_session_factory, funded_user
) -> None:
    with postgres_session_factory() as db, pytest.raises(InsufficientCashError):
        execute_trade(
            db,
            user_id=funded_user,
            request=TradeRequest(symbol="TCS", side=TradeSide.BUY, quantity=2),
            quote=_quote(),
            idempotency_key=uuid4(),
        )

    with postgres_session_factory() as db:
        user = db.get(User, funded_user)
        trade_count = db.scalar(
            select(func.count()).select_from(Trade).where(Trade.user_id == funded_user)
        )
        holding_count = db.scalar(
            select(func.count())
            .select_from(Holding)
            .where(Holding.user_id == funded_user)
        )
        assert user is not None and user.cash == Decimal("1000.00")
        assert trade_count == 0
        assert holding_count == 0


def test_duplicate_idempotency_key_returns_the_original_execution(
    postgres_session_factory, funded_user
) -> None:
    key = uuid4()
    with postgres_session_factory() as db:
        first = execute_trade(
            db,
            user_id=funded_user,
            request=_trade_request(),
            quote=_quote(),
            idempotency_key=key,
        )
    with postgres_session_factory() as db:
        replay = execute_trade(
            db,
            user_id=funded_user,
            request=_trade_request(),
            quote=_quote(),
            idempotency_key=key,
        )

    assert first.replayed is False
    assert replay.replayed is True
    assert replay.trade.id == first.trade.id


def test_concurrent_buys_cannot_overspend(
    postgres_session_factory, funded_user
) -> None:
    def buy(key: object) -> str:
        with postgres_session_factory() as db:
            try:
                result: TradeResult = execute_trade(
                    db,
                    user_id=funded_user,
                    request=_trade_request(),
                    quote=_quote(),
                    idempotency_key=key,
                )
                return "filled" if not result.replayed else "replayed"
            except InsufficientCashError:
                return "rejected"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(buy, (uuid4(), uuid4())))

    with postgres_session_factory() as db:
        user = db.get(User, funded_user)
        holding = db.scalar(select(Holding).where(Holding.user_id == funded_user))
        trades = db.scalars(select(Trade).where(Trade.user_id == funded_user)).all()
    assert sorted(results) == ["filled", "rejected"]
    assert user is not None and user.cash >= 0
    assert holding is not None and holding.quantity == 1
    assert len(trades) == 1
