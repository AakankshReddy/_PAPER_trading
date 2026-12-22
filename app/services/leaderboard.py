"""Public leaderboard based on the latest recorded portfolio valuation."""

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models import PortfolioSnapshot, User
from app.schemas import LeaderboardEntry


def calculate_return_percent(equity: Decimal, initial_cash: Decimal) -> Decimal:
    """Calculate percentage return from initial virtual capital."""
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    return ((equity - initial_cash) / initial_cash * Decimal(100)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def get_leaderboard(db: Session, limit: int) -> list[LeaderboardEntry]:
    """Rank accounts with a complete saved valuation; expose display names only."""
    latest_dates = (
        select(
            PortfolioSnapshot.user_id.label("user_id"),
            func.max(PortfolioSnapshot.snapshot_date).label("snapshot_date"),
        )
        .group_by(PortfolioSnapshot.user_id)
        .subquery()
    )
    rows = db.execute(
        select(User.display_name, User.initial_cash, PortfolioSnapshot.equity)
        .join(
            latest_dates,
            and_(
                latest_dates.c.user_id == User.id,
            ),
        )
        .join(
            PortfolioSnapshot,
            and_(
                PortfolioSnapshot.user_id == User.id,
                PortfolioSnapshot.snapshot_date == latest_dates.c.snapshot_date,
            ),
        )
        .where(
            PortfolioSnapshot.valuation_available.is_(True),
            PortfolioSnapshot.valuation_fresh.is_(True),
            PortfolioSnapshot.equity.is_not(None),
            User.initial_cash > 0,
        )
    ).all()
    db.commit()

    entries = [
        (display_name, equity, calculate_return_percent(equity, initial_cash))
        for display_name, initial_cash, equity in rows
    ]
    entries.sort(key=lambda row: (-row[2], row[0].casefold()))
    return [
        LeaderboardEntry(
            rank=index, display_name=name, equity=equity, return_percent=percent
        )
        for index, (name, equity, percent) in enumerate(entries[:limit], start=1)
    ]
