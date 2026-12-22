"""Portfolio valuation, returns, and Nifty benchmark calculations."""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import Holding, PortfolioSnapshot, Trade, User
from app.schemas import (
    HoldingResponse,
    PortfolioResponse,
    ReturnSnapshotResponse,
    ReturnsResponse,
)
from app.services.charges import money
from app.services.prices import (
    PriceUnavailableError,
    get_latest_quote,
    get_nifty_return,
    is_quote_stale,
)


@dataclass(frozen=True)
class PortfolioData:
    user: User
    holdings: list[Holding]
    realized_pnl: Decimal


def _load_portfolio_data(db: Session, user_id: int) -> PortfolioData:
    """Load one user's cash, positions, and realized P&L under the account lock."""
    user = db.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise LookupError("Account not found")
    holdings = list(
        db.scalars(
            select(Holding).where(Holding.user_id == user_id).order_by(Holding.symbol)
        ).all()
    )
    realized = db.scalar(
        select(func.coalesce(func.sum(Trade.realized_pnl), 0)).where(
            Trade.user_id == user_id
        )
    )
    db.commit()
    return PortfolioData(
        user=user, holdings=holdings, realized_pnl=Decimal(realized or 0)
    )


def _record_daily_snapshot(
    db: Session, user_id: int, portfolio: PortfolioResponse
) -> None:
    """Persist the first valuation requested for a user on each local calendar day."""
    captured_at = datetime.now(UTC)
    snapshot_date = captured_at.astimezone(ZoneInfo("Asia/Kolkata")).date()
    insert_statement = pg_insert(PortfolioSnapshot).values(
        user_id=user_id,
        snapshot_date=snapshot_date,
        captured_at=captured_at,
        cash=portfolio.cash,
        equity=portfolio.equity,
        realized_pnl=portfolio.realized_pnl,
        unrealized_pnl=portfolio.unrealized_pnl,
        total_return=portfolio.total_return,
        total_return_percent=portfolio.total_return_percent,
        valuation_available=portfolio.valuation_available,
        valuation_fresh=portfolio.valuation_fresh,
    )
    statement = insert_statement.on_conflict_do_update(
        constraint="uq_portfolio_snapshots_user_date",
        set_={
            "captured_at": insert_statement.excluded.captured_at,
            "cash": insert_statement.excluded.cash,
            "equity": insert_statement.excluded.equity,
            "realized_pnl": insert_statement.excluded.realized_pnl,
            "unrealized_pnl": insert_statement.excluded.unrealized_pnl,
            "total_return": insert_statement.excluded.total_return,
            "total_return_percent": insert_statement.excluded.total_return_percent,
            "valuation_available": insert_statement.excluded.valuation_available,
            "valuation_fresh": insert_statement.excluded.valuation_fresh,
        },
        where=or_(
            and_(
                PortfolioSnapshot.valuation_available.is_(False),
                insert_statement.excluded.valuation_available.is_(True),
            ),
            and_(
                PortfolioSnapshot.valuation_fresh.is_(False),
                insert_statement.excluded.valuation_fresh.is_(True),
            ),
        ),
    )
    db.execute(statement)
    db.commit()


def build_portfolio(db: Session, user_id: int) -> tuple[PortfolioResponse, datetime]:
    """Value positions using current provider data and report stale/missing quotes."""
    data = _load_portfolio_data(db, user_id)
    holding_responses: list[HoldingResponse] = []
    total_cost_basis = Decimal("0.00")
    total_market_value = Decimal("0.00")
    valuation_available = True
    valuation_fresh = True

    for holding in data.holdings:
        cost_basis = money(holding.avg_price * holding.quantity)
        total_cost_basis += cost_basis
        try:
            quote = get_latest_quote(holding.symbol)
            stale = is_quote_stale(quote)
            market_value = money(quote.price * holding.quantity)
            unrealized = money(market_value - cost_basis)
            quote_price = quote.price
            quote_time = quote.observed_at
            total_market_value += market_value
            if stale:
                valuation_fresh = False
        except PriceUnavailableError:
            stale = True
            valuation_available = False
            valuation_fresh = False
            market_value = None
            unrealized = None
            quote_price = None
            quote_time = None

        holding_responses.append(
            HoldingResponse(
                symbol=holding.symbol,
                quantity=holding.quantity,
                average_cost=holding.avg_price,
                current_price=quote_price,
                cost_basis=cost_basis,
                market_value=market_value,
                unrealized_pnl=unrealized,
                quote_observed_at=quote_time,
                quote_stale=stale,
            )
        )

    current_market_value: Decimal | None = (
        total_market_value if valuation_available else None
    )
    unrealized_pnl: Decimal | None = (
        money(total_market_value - total_cost_basis) if valuation_available else None
    )
    equity: Decimal | None = (
        money(data.user.cash + total_market_value) if valuation_available else None
    )
    total_return: Decimal | None = (
        money(equity - data.user.initial_cash) if equity is not None else None
    )
    return_percent = (
        (
            (equity - data.user.initial_cash) / data.user.initial_cash * Decimal(100)
        ).quantize(Decimal("0.01"))
        if equity is not None and data.user.initial_cash > 0
        else None
    )

    portfolio = PortfolioResponse(
        cash=data.user.cash,
        initial_cash=data.user.initial_cash,
        holdings=holding_responses,
        invested_cost_basis=money(total_cost_basis),
        current_market_value=current_market_value,
        realized_pnl=money(data.realized_pnl),
        unrealized_pnl=unrealized_pnl,
        equity=equity,
        total_return=total_return,
        total_return_percent=return_percent,
        valuation_available=valuation_available,
        valuation_fresh=valuation_fresh,
    )
    _record_daily_snapshot(db, user_id, portfolio)
    return portfolio, data.user.created_at


def build_returns(db: Session, user_id: int) -> ReturnsResponse:
    """Report current portfolio return and a passive Nifty price benchmark."""
    portfolio, created_at = build_portfolio(db, user_id)
    benchmark: Decimal | None
    try:
        benchmark = get_nifty_return(created_at.date())
    except PriceUnavailableError:
        benchmark = None
    snapshots = db.scalars(
        select(PortfolioSnapshot)
        .where(PortfolioSnapshot.user_id == user_id)
        .order_by(PortfolioSnapshot.snapshot_date)
    ).all()
    history = [
        ReturnSnapshotResponse(
            snapshot_date=snapshot.snapshot_date,
            captured_at=snapshot.captured_at,
            equity=snapshot.equity,
            total_return=snapshot.total_return,
            total_return_percent=snapshot.total_return_percent,
            valuation_available=snapshot.valuation_available,
            valuation_fresh=snapshot.valuation_fresh,
        )
        for snapshot in snapshots
    ]
    db.commit()
    return ReturnsResponse(
        initial_cash=portfolio.initial_cash,
        current_equity=portfolio.equity,
        total_return=portfolio.total_return,
        total_return_percent=portfolio.total_return_percent,
        nifty_return_percent=benchmark,
        benchmark_start_date=created_at,
        valuation_available=portfolio.valuation_available,
        valuation_fresh=portfolio.valuation_fresh,
        history=history,
    )
