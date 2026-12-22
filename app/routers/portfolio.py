"""Authenticated portfolio and return endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.routers.auth import get_current_user
from app.schemas import PortfolioResponse, ReturnsResponse
from app.services.portfolio import build_portfolio, build_returns

router = APIRouter(prefix="/portfolio", tags=["portfolio"])
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get("", response_model=PortfolioResponse)
def portfolio_summary(db: DbSession, user: CurrentUser) -> PortfolioResponse:
    """Return cash, holdings, equity, P&L, and quote freshness."""
    portfolio, _ = build_portfolio(db, user.id)
    return portfolio


@router.get("/returns", response_model=ReturnsResponse)
def portfolio_returns(db: DbSession, user: CurrentUser) -> ReturnsResponse:
    """Return current performance and Nifty 50 since account creation."""
    return build_returns(db, user.id)
