"""Authenticated paper BUY and SELL routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Trade, User
from app.routers.auth import get_current_user
from app.schemas import TradeRequest, TradeResponse
from app.services.prices import PriceUnavailableError, get_latest_quote
from app.services.trading import (
    IdempotencyConflictError,
    InsufficientCashError,
    InsufficientHoldingsError,
    MarketClosedError,
    StaleQuoteError,
    UserNotFoundError,
    execute_trade,
)

router = APIRouter(prefix="/trades", tags=["trades"])
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
def create_trade(
    payload: TradeRequest,
    db: DbSession,
    user: CurrentUser,
    idempotency_key: Annotated[UUID, Header(alias="Idempotency-Key")],
) -> TradeResponse:
    """Execute one trade at a fresh server-side quote."""
    try:
        quote = get_latest_quote(payload.symbol)
    except PriceUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc

    try:
        result = execute_trade(
            db,
            user_id=user.id,
            request=payload,
            quote=quote,
            idempotency_key=idempotency_key,
        )
    except InsufficientCashError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Insufficient virtual cash"
        ) from exc
    except InsufficientHoldingsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Insufficient holdings"
        ) from exc
    except StaleQuoteError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    except IdempotencyConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Idempotency-Key was already used for a different trade",
        ) from exc
    except MarketClosedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Account not found"
        ) from exc

    trade = result.trade
    return TradeResponse(
        id=trade.id,
        symbol=trade.symbol,
        side=trade.side,
        quantity=trade.quantity,
        price=trade.price,
        gross_value=trade.gross_value,
        brokerage=trade.brokerage,
        stt=trade.stt,
        exchange_charges=trade.exchange_charges,
        sebi_charges=trade.sebi_charges,
        stamp_duty=trade.stamp_duty,
        gst=trade.gst,
        charges=trade.charges,
        realized_pnl=trade.realized_pnl,
        strategy_tag=trade.strategy_tag,
        created_at=trade.created_at,
        replayed=result.replayed,
    )


@router.get("", response_model=list[TradeResponse])
def list_trades(
    db: DbSession,
    user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[TradeResponse]:
    """List the authenticated user's trade history, newest first."""
    trades = db.scalars(
        select(Trade)
        .where(Trade.user_id == user.id)
        .order_by(Trade.created_at.desc(), Trade.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    db.commit()
    return [
        TradeResponse(
            id=trade.id,
            symbol=trade.symbol,
            side=trade.side,
            quantity=trade.quantity,
            price=trade.price,
            gross_value=trade.gross_value,
            brokerage=trade.brokerage,
            stt=trade.stt,
            exchange_charges=trade.exchange_charges,
            sebi_charges=trade.sebi_charges,
            stamp_duty=trade.stamp_duty,
            gst=trade.gst,
            charges=trade.charges,
            realized_pnl=trade.realized_pnl,
            strategy_tag=trade.strategy_tag,
            created_at=trade.created_at,
        )
        for trade in trades
    ]
