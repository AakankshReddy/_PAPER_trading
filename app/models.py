"""SQLAlchemy database models."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    """A registered user and their virtual cash projection."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("cash >= 0", name="ck_users_cash_nonnegative"),
        CheckConstraint("initial_cash >= 0", name="ck_users_initial_cash_nonnegative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    initial_cash: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    cash: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Holding(Base):
    """Current position projection reconciled from the user's trades."""

    __tablename__ = "holdings"
    __table_args__ = (
        UniqueConstraint("user_id", "symbol", name="uq_holdings_user_symbol"),
        CheckConstraint("quantity > 0", name="ck_holdings_quantity_positive"),
        CheckConstraint("avg_price >= 0", name="ck_holdings_avg_price_nonnegative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_price: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class Trade(Base):
    """Append-only simulated execution and cash/position event."""

    __tablename__ = "trades"
    __table_args__ = (
        CheckConstraint("side IN ('BUY', 'SELL')", name="ck_trades_side_valid"),
        CheckConstraint("quantity > 0", name="ck_trades_quantity_positive"),
        CheckConstraint("price > 0", name="ck_trades_price_positive"),
        CheckConstraint("charges >= 0", name="ck_trades_charges_nonnegative"),
        UniqueConstraint(
            "user_id", "idempotency_key", name="uq_trades_user_idempotency_key"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(String(36), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    side: Mapped[str] = mapped_column(String(4), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    gross_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    brokerage: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    stt: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    exchange_charges: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    sebi_charges: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    stamp_duty: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    gst: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    charges: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    realized_pnl: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    strategy_tag: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class PortfolioSnapshot(Base):
    """Daily point-in-time portfolio valuation captured from the API."""

    __tablename__ = "portfolio_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "snapshot_date", name="uq_portfolio_snapshots_user_date"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    cash: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    equity: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    realized_pnl: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    unrealized_pnl: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )
    total_return: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    total_return_percent: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    valuation_available: Mapped[bool] = mapped_column(Boolean, nullable=False)
    valuation_fresh: Mapped[bool] = mapped_column(Boolean, nullable=False)


class Alert(Base):
    """One-time price threshold alert owned by a user."""

    __tablename__ = "alerts"
    __table_args__ = (
        CheckConstraint(
            "condition IN ('ABOVE', 'BELOW')", name="ck_alerts_condition_valid"
        ),
        CheckConstraint("target_price > 0", name="ck_alerts_target_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    condition: Mapped[str] = mapped_column(String(5), nullable=False)
    target_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    triggered_price: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )
    triggered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
