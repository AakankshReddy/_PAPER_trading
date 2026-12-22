"""Public NSE stock quote and historical price routes."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas import PriceBarResponse, QuoteResponse
from app.services.prices import (
    InvalidSymbolError,
    PriceUnavailableError,
    get_historical_prices,
    get_latest_quote,
    is_quote_stale,
)

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/{symbol}", response_model=QuoteResponse)
def latest_stock_price(symbol: str) -> QuoteResponse:
    """Return the latest available quote and its freshness status."""
    try:
        quote = get_latest_quote(symbol)
    except InvalidSymbolError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except PriceUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc
    return QuoteResponse(
        symbol=quote.symbol,
        price=quote.price,
        observed_at=quote.observed_at,
        stale=is_quote_stale(quote),
    )


@router.get("/{symbol}/history", response_model=list[PriceBarResponse])
def historical_stock_prices(
    symbol: str,
    period: Annotated[str, Query()] = "1mo",
) -> list[PriceBarResponse]:
    """Return daily OHLCV history for one supported period."""
    try:
        bars = get_historical_prices(symbol, period)
    except InvalidSymbolError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except PriceUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc
    return [PriceBarResponse.model_validate(bar) for bar in bars]
