"""Atomic simulated trade execution and account projections."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Holding, Trade, User
from app.schemas import TradeRequest
from app.services.charges import calculate_charges, money
from app.services.market_hours import is_nse_session_open
from app.services.prices import Quote, is_quote_stale, normalize_symbol

AVERAGE_PRICE_QUANTUM = Decimal("0.00000001")


class TradeRejectedError(Exception):
    """Base class for expected trade validation failures."""


class InsufficientCashError(TradeRejectedError):
    """Raised when an account cannot afford a buy and its charges."""


class InsufficientHoldingsError(TradeRejectedError):
    """Raised when an account does not own enough shares to sell."""


class StaleQuoteError(TradeRejectedError):
    """Raised when the quote is not fresh enough for an execution."""


class MarketClosedError(TradeRejectedError):
    """Raised when a non-demo trade falls outside regular NSE hours."""


class IdempotencyConflictError(TradeRejectedError):
    """Raised when an idempotency key is reused for different trade input."""


class UserNotFoundError(TradeRejectedError):
    """Raised when the authenticated account no longer exists."""


@dataclass(frozen=True)
class TradeResult:
    trade: Trade
    replayed: bool


def calculate_average_cost(
    old_quantity: int,
    old_average: Decimal,
    added_quantity: int,
    execution_price: Decimal,
    buy_charges: Decimal,
) -> Decimal:
    """Return weighted average cost, including all charges on the new buy."""
    if old_quantity < 0 or added_quantity <= 0 or old_average < 0:
        raise ValueError("quantities and average cost are invalid")
    total_quantity = old_quantity + added_quantity
    new_cost_basis = (
        old_average * old_quantity + execution_price * added_quantity + buy_charges
    )
    return (new_cost_basis / total_quantity).quantize(
        AVERAGE_PRICE_QUANTUM, rounding=ROUND_HALF_UP
    )


def execute_trade(
    db: Session,
    *,
    user_id: int,
    request: TradeRequest,
    quote: Quote,
    idempotency_key: UUID,
) -> TradeResult:
    """Apply an execution, cash update, holding update, and history row atomically."""
    symbol = normalize_symbol(request.symbol)
    if quote.symbol != symbol:
        raise StaleQuoteError("Quote does not match the requested symbol")

    with db.begin():
        user = db.scalar(select(User).where(User.id == user_id).with_for_update())
        if user is None:
            raise UserNotFoundError

        existing = db.scalar(
            select(Trade).where(
                Trade.user_id == user_id,
                Trade.idempotency_key == str(idempotency_key),
            )
        )
        if existing is not None:
            same_command = (
                existing.symbol == symbol
                and existing.side == request.side.value
                and existing.quantity == request.quantity
                and existing.strategy_tag == request.strategy_tag
            )
            if not same_command:
                raise IdempotencyConflictError
            return TradeResult(trade=existing, replayed=True)

        now = datetime.now(UTC)
        settings = get_settings()
        if not is_nse_session_open(now, demo_mode=settings.demo_mode):
            raise MarketClosedError("NSE regular trading hours are closed")
        if quote.observed_at > now + timedelta(seconds=5) or is_quote_stale(
            quote, now=now
        ):
            raise StaleQuoteError(
                "A fresh market price is not available; retry shortly"
            )

        price = money(quote.price)
        gross_value = money(price * request.quantity)
        charges = calculate_charges(request.side.value, gross_value)
        holding = db.scalar(
            select(Holding)
            .where(Holding.user_id == user_id, Holding.symbol == symbol)
            .with_for_update()
        )

        realized_pnl: Decimal | None = None
        if request.side.value == "BUY":
            total_cost = money(gross_value + charges.total)
            if user.cash < total_cost:
                raise InsufficientCashError
            old_quantity = holding.quantity if holding else 0
            new_quantity = old_quantity + request.quantity
            new_average = calculate_average_cost(
                old_quantity,
                holding.avg_price if holding else Decimal(0),
                request.quantity,
                price,
                charges.total,
            )
            user.cash = money(user.cash - total_cost)
            if holding is None:
                holding = Holding(
                    user_id=user_id,
                    symbol=symbol,
                    quantity=new_quantity,
                    avg_price=new_average,
                )
                db.add(holding)
            else:
                holding.quantity = new_quantity
                holding.avg_price = new_average
        else:
            if holding is None or holding.quantity < request.quantity:
                raise InsufficientHoldingsError
            net_proceeds = money(gross_value - charges.total)
            realized_pnl = money(
                request.quantity * (price - holding.avg_price) - charges.total
            )
            user.cash = money(user.cash + net_proceeds)
            holding.quantity -= request.quantity
            if holding.quantity == 0:
                db.delete(holding)

        trade = Trade(
            user_id=user_id,
            idempotency_key=str(idempotency_key),
            symbol=symbol,
            side=request.side.value,
            quantity=request.quantity,
            price=price,
            gross_value=gross_value,
            brokerage=charges.brokerage,
            stt=charges.stt,
            exchange_charges=charges.exchange_charges,
            sebi_charges=charges.sebi_charges,
            stamp_duty=charges.stamp_duty,
            gst=charges.gst,
            charges=charges.total,
            realized_pnl=realized_pnl,
            strategy_tag=request.strategy_tag,
        )
        db.add(trade)
        db.flush()
        return TradeResult(trade=trade, replayed=False)
