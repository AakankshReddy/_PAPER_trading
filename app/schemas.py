"""Public request and response schemas."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]
Symbol = Annotated[
    str, StringConstraints(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9&.-]+$")
]


class RegisterRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: Password


class LoginRequest(BaseModel):
    email: EmailStr
    password: Password


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str
    email: EmailStr
    cash: Decimal
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class QuoteResponse(BaseModel):
    symbol: str
    price: Decimal
    currency: str = "INR"
    observed_at: datetime
    stale: bool


class PriceBarResponse(BaseModel):
    observed_at: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


class TradeSide(StrEnum):
    BUY = "BUY"
    SELL = "SELL"


class TradeRequest(BaseModel):
    symbol: Symbol
    side: TradeSide
    quantity: int = Field(gt=0, le=1_000_000, strict=True)
    strategy_tag: str | None = Field(default=None, max_length=80)


class TradeResponse(BaseModel):
    id: int
    symbol: str
    side: TradeSide
    quantity: int
    price: Decimal
    gross_value: Decimal
    brokerage: Decimal
    stt: Decimal
    exchange_charges: Decimal
    sebi_charges: Decimal
    stamp_duty: Decimal
    gst: Decimal
    charges: Decimal
    realized_pnl: Decimal | None
    strategy_tag: str | None
    created_at: datetime
    replayed: bool = False


class HoldingResponse(BaseModel):
    symbol: str
    quantity: int
    average_cost: Decimal
    current_price: Decimal | None
    cost_basis: Decimal
    market_value: Decimal | None
    unrealized_pnl: Decimal | None
    quote_observed_at: datetime | None
    quote_stale: bool


class PortfolioResponse(BaseModel):
    cash: Decimal
    initial_cash: Decimal
    holdings: list[HoldingResponse]
    invested_cost_basis: Decimal
    current_market_value: Decimal | None
    realized_pnl: Decimal
    unrealized_pnl: Decimal | None
    equity: Decimal | None
    total_return: Decimal | None
    total_return_percent: Decimal | None
    valuation_available: bool
    valuation_fresh: bool


class ReturnsResponse(BaseModel):
    initial_cash: Decimal
    current_equity: Decimal | None
    total_return: Decimal | None
    total_return_percent: Decimal | None
    nifty_return_percent: Decimal | None
    benchmark_start_date: datetime
    valuation_available: bool
    valuation_fresh: bool
    history: list["ReturnSnapshotResponse"]


class ReturnSnapshotResponse(BaseModel):
    snapshot_date: date
    captured_at: datetime
    equity: Decimal | None
    total_return: Decimal | None
    total_return_percent: Decimal | None
    valuation_available: bool
    valuation_fresh: bool


class AlertCondition(StrEnum):
    ABOVE = "ABOVE"
    BELOW = "BELOW"


class AlertCreateRequest(BaseModel):
    symbol: Symbol
    condition: AlertCondition
    target_price: Decimal = Field(gt=0, max_digits=14, decimal_places=2)


class AlertResponse(BaseModel):
    id: int
    symbol: str
    condition: AlertCondition
    target_price: Decimal
    triggered_price: Decimal | None
    triggered_at: datetime | None
    created_at: datetime


class LeaderboardEntry(BaseModel):
    rank: int
    display_name: str
    equity: Decimal
    return_percent: Decimal


class BacktestRequest(BaseModel):
    symbol: Symbol
    start_date: date
    end_date: date
    short_window: int = Field(ge=2, le=200, strict=True)
    long_window: int = Field(ge=3, le=500, strict=True)

    @model_validator(mode="after")
    def validate_backtest_period(self) -> "BacktestRequest":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        if self.long_window <= self.short_window:
            raise ValueError("long_window must be greater than short_window")
        if (self.end_date - self.start_date).days > 5 * 366:
            raise ValueError("Backtest period cannot exceed five years")
        return self


class BacktestTradeResponse(BaseModel):
    side: TradeSide
    quantity: int
    price: Decimal
    charges: Decimal
    executed_at: datetime


class EquityPointResponse(BaseModel):
    date: date
    equity: Decimal


class BacktestResponse(BaseModel):
    symbol: str
    short_window: int
    long_window: int
    initial_equity: Decimal
    final_equity: Decimal
    total_return_percent: Decimal
    benchmark_return_percent: Decimal
    max_drawdown_percent: Decimal
    trades: list[BacktestTradeResponse]
    equity_curve: list[EquityPointResponse]
