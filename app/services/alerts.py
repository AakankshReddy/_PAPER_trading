"""Price alert evaluation and persistence."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Alert
from app.services.prices import (
    PriceUnavailableError,
    get_latest_quote,
    is_quote_stale,
    normalize_symbol,
)


def alert_is_triggered(condition: str, target_price: Decimal, price: Decimal) -> bool:
    """Evaluate a threshold using inclusive ABOVE/BELOW comparisons."""
    if condition == "ABOVE":
        return price >= target_price
    if condition == "BELOW":
        return price <= target_price
    raise ValueError("condition must be ABOVE or BELOW")


def create_alert(
    db: Session, *, user_id: int, symbol: str, condition: str, target_price: Decimal
) -> Alert:
    """Create a one-time price alert for an authenticated user."""
    alert = Alert(
        user_id=user_id,
        symbol=normalize_symbol(symbol),
        condition=condition,
        target_price=target_price,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def list_user_alerts(db: Session, user_id: int) -> list[Alert]:
    """Return alerts owned by one user, newest first."""
    alerts = list(
        db.scalars(
            select(Alert)
            .where(Alert.user_id == user_id)
            .order_by(Alert.created_at.desc())
        ).all()
    )
    db.commit()
    return alerts


def delete_user_alert(db: Session, user_id: int, alert_id: int) -> bool:
    """Delete an alert only when it belongs to the authenticated user."""
    alert = db.scalar(
        select(Alert).where(Alert.id == alert_id, Alert.user_id == user_id)
    )
    if alert is None:
        db.rollback()
        return False
    db.delete(alert)
    db.commit()
    return True


def check_active_alerts(db: Session) -> int:
    """Check active alerts and atomically mark each newly satisfied alert once."""
    alerts = list(
        db.scalars(
            select(Alert).where(Alert.triggered_at.is_(None)).order_by(Alert.id)
        ).all()
    )
    db.commit()
    symbols = {alert.symbol for alert in alerts}
    quotes = {}
    for symbol in symbols:
        try:
            quote = get_latest_quote(symbol)
        except PriceUnavailableError:
            continue
        if not is_quote_stale(quote):
            quotes[symbol] = quote

    triggered_count = 0
    for alert in alerts:
        quote = quotes.get(alert.symbol)
        if quote is None or not alert_is_triggered(
            alert.condition, alert.target_price, quote.price
        ):
            continue
        result = db.execute(
            update(Alert)
            .where(Alert.id == alert.id, Alert.triggered_at.is_(None))
            .values(triggered_at=datetime.now(UTC), triggered_price=quote.price)
        )
        triggered_count += result.rowcount or 0
    db.commit()
    return triggered_count
