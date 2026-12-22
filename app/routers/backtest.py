"""Historical moving-average backtest endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.models import User
from app.routers.auth import get_current_user
from app.schemas import (
    BacktestRequest,
    BacktestResponse,
    BacktestTradeResponse,
    EquityPointResponse,
)
from app.services.backtest import run_historical_backtest
from app.services.prices import InvalidSymbolError, PriceUnavailableError

router = APIRouter(prefix="/backtest", tags=["backtesting"])
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=BacktestResponse)
def backtest(payload: BacktestRequest, _user: CurrentUser) -> BacktestResponse:
    """Run a long-only moving-average crossover simulation."""
    try:
        result = run_historical_backtest(
            symbol=payload.symbol,
            start_date=payload.start_date,
            end_date=payload.end_date,
            short_window=payload.short_window,
            long_window=payload.long_window,
        )
    except (InvalidSymbolError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except PriceUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc
    return BacktestResponse(
        symbol=result.symbol,
        short_window=result.short_window,
        long_window=result.long_window,
        initial_equity=result.initial_equity,
        final_equity=result.final_equity,
        total_return_percent=result.total_return_percent,
        benchmark_return_percent=result.benchmark_return_percent,
        max_drawdown_percent=result.max_drawdown_percent,
        trades=[
            BacktestTradeResponse(
                side=trade.side,
                quantity=trade.quantity,
                price=trade.price,
                charges=trade.charges,
                executed_at=trade.executed_at,
            )
            for trade in result.trades
        ],
        equity_curve=[
            EquityPointResponse(date=point_date, equity=equity)
            for point_date, equity in result.equity_curve
        ],
    )
