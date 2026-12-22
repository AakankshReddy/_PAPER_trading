"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import alerts, auth, backtest, leaderboard, portfolio, stocks, trades
from app.services.scheduler import start_scheduler, stop_scheduler

DbSession = Annotated[Session, Depends(get_db)]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    scheduler_started = start_scheduler()
    try:
        yield
    finally:
        if scheduler_started:
            stop_scheduler()


app = FastAPI(
    title="NSE Paper Trading API",
    description="Educational paper trading for NSE-listed equities. No real orders or money.",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(auth.router)
app.include_router(stocks.router)
app.include_router(trades.router)
app.include_router(portfolio.router)
app.include_router(alerts.router)
app.include_router(leaderboard.router)
app.include_router(backtest.router)


@app.get("/health", tags=["health"])
def health_check(db: DbSession) -> dict[str, str]:
    """Report API and PostgreSQL readiness."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from exc
    return {"status": "ok", "database": "ok"}
