"""NSE market data access with a replaceable yfinance provider."""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from threading import Lock

import yfinance as yf

from app.config import get_settings

SYMBOL_PATTERN = re.compile(r"^[A-Z0-9&.-]{1,32}$")


class InvalidSymbolError(ValueError):
    """Raised when a requested symbol does not meet the platform format."""


class PriceUnavailableError(RuntimeError):
    """Raised when the provider has no usable quote or history."""


@dataclass(frozen=True)
class Quote:
    symbol: str
    price: Decimal
    observed_at: datetime


@dataclass(frozen=True)
class PriceBar:
    observed_at: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


_quote_cache: dict[str, tuple[datetime, Quote]] = {}
_cache_lock = Lock()


def normalize_symbol(symbol: str) -> str:
    """Normalize an NSE symbol and reject unsupported characters."""
    normalized = symbol.strip().upper()
    if not SYMBOL_PATTERN.fullmatch(normalized):
        raise InvalidSymbolError("Invalid NSE symbol")
    return normalized


def _to_decimal(value: object) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise PriceUnavailableError("Market data contained an invalid price") from exc
    if not result.is_finite() or result <= 0:
        raise PriceUnavailableError("Market data contained a non-positive price")
    return result.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _to_utc(value: object) -> datetime:
    observed_at = value.to_pydatetime() if hasattr(value, "to_pydatetime") else value
    if not isinstance(observed_at, datetime):
        raise PriceUnavailableError("Market data timestamp is invalid")
    if observed_at.tzinfo is None:
        raise PriceUnavailableError("Market data timestamp has no timezone")
    return observed_at.astimezone(UTC)


def get_latest_quote(symbol: str, *, use_cache: bool = True) -> Quote:
    """Fetch the most recent one-minute close and its bar timestamp."""
    normalized = normalize_symbol(symbol)
    settings = get_settings()
    now = datetime.now(UTC)

    if use_cache and settings.price_cache_ttl_seconds:
        with _cache_lock:
            cached = _quote_cache.get(normalized)
            if cached and now - cached[0] <= timedelta(
                seconds=settings.price_cache_ttl_seconds
            ):
                return cached[1]

    try:
        history = yf.Ticker(f"{normalized}.NS").history(
            period="1d",
            interval="1m",
            auto_adjust=False,
            prepost=False,
            actions=False,
        )
    except Exception as exc:
        raise PriceUnavailableError("Market data provider is unavailable") from exc

    if history.empty or "Close" not in history.columns:
        raise PriceUnavailableError(
            "No recent market data is available for this symbol"
        )

    latest = history.iloc[-1]
    quote = Quote(
        symbol=normalized,
        price=_to_decimal(latest["Close"]),
        observed_at=_to_utc(history.index[-1]),
    )
    if use_cache and settings.price_cache_ttl_seconds:
        with _cache_lock:
            _quote_cache[normalized] = (now, quote)
    return quote


def is_quote_stale(quote: Quote, *, now: datetime | None = None) -> bool:
    """Return whether the timestamped quote exceeds the configured age."""
    current_time = now or datetime.now(UTC)
    return current_time - quote.observed_at > timedelta(
        seconds=get_settings().max_price_age_seconds
    )


def get_historical_prices(symbol: str, period: str) -> list[PriceBar]:
    """Fetch daily OHLCV bars for a supported yfinance history period."""
    normalized = normalize_symbol(symbol)
    if period not in {"1mo", "3mo", "6mo", "1y", "2y", "5y"}:
        raise ValueError("Unsupported history period")
    try:
        history = yf.Ticker(f"{normalized}.NS").history(
            period=period,
            interval="1d",
            auto_adjust=False,
            actions=False,
        )
    except Exception as exc:
        raise PriceUnavailableError("Market data provider is unavailable") from exc

    if history.empty:
        raise PriceUnavailableError(
            "No historical market data is available for this symbol"
        )

    bars: list[PriceBar] = []
    try:
        for timestamp, row in history.iterrows():
            bars.append(
                PriceBar(
                    observed_at=_to_utc(timestamp),
                    open=_to_decimal(row["Open"]),
                    high=_to_decimal(row["High"]),
                    low=_to_decimal(row["Low"]),
                    close=_to_decimal(row["Close"]),
                    volume=int(row["Volume"]),
                )
            )
    except (KeyError, TypeError, ValueError) as exc:
        raise PriceUnavailableError(
            "Market data provider returned malformed history"
        ) from exc
    return bars


def get_nifty_return(start_date: date) -> Decimal:
    """Return Nifty 50 price return from the first available close since date.

    This is a simple buy-and-hold benchmark for the initial virtual capital;
    it does not model deposits, withdrawals, dividends, or portfolio cash flows.
    """
    try:
        history = yf.Ticker("^NSEI").history(
            start=start_date.isoformat(),
            interval="1d",
            auto_adjust=True,
            actions=False,
        )
    except Exception as exc:
        raise PriceUnavailableError("Nifty 50 market data is unavailable") from exc
    if history.empty or "Close" not in history.columns:
        raise PriceUnavailableError("Nifty 50 history is unavailable")
    try:
        first = Decimal(str(history.iloc[0]["Close"]))
        latest = Decimal(str(history.iloc[-1]["Close"]))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise PriceUnavailableError("Nifty 50 history is malformed") from exc
    if not first.is_finite() or not latest.is_finite() or first <= 0:
        raise PriceUnavailableError("Nifty 50 history is malformed")
    return (((latest - first) / first) * Decimal(100)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def get_prices_between(symbol: str, start_date: date, end_date: date) -> list[PriceBar]:
    """Fetch adjusted daily bars for backtesting over an inclusive date range."""
    normalized = normalize_symbol(symbol)
    if end_date <= start_date:
        raise ValueError("end_date must be after start_date")
    try:
        history = yf.Ticker(f"{normalized}.NS").history(
            start=start_date.isoformat(),
            end=(end_date + timedelta(days=1)).isoformat(),
            interval="1d",
            auto_adjust=True,
            actions=False,
        )
    except Exception as exc:
        raise PriceUnavailableError("Historical market data is unavailable") from exc
    if history.empty:
        raise PriceUnavailableError(
            "No historical market data is available for this period"
        )

    bars: list[PriceBar] = []
    try:
        for timestamp, row in history.iterrows():
            bars.append(
                PriceBar(
                    observed_at=_to_utc(timestamp),
                    open=_to_decimal(row["Open"]),
                    high=_to_decimal(row["High"]),
                    low=_to_decimal(row["Low"]),
                    close=_to_decimal(row["Close"]),
                    volume=int(row["Volume"]),
                )
            )
    except (KeyError, TypeError, ValueError) as exc:
        raise PriceUnavailableError(
            "Market data provider returned malformed history"
        ) from exc
    return bars


def get_nifty_prices_between(start_date: date, end_date: date) -> list[Decimal]:
    """Fetch adjusted daily Nifty 50 closes for a benchmark period."""
    if end_date <= start_date:
        raise ValueError("end_date must be after start_date")
    try:
        history = yf.Ticker("^NSEI").history(
            start=start_date.isoformat(),
            end=(end_date + timedelta(days=1)).isoformat(),
            interval="1d",
            auto_adjust=True,
            actions=False,
        )
    except Exception as exc:
        raise PriceUnavailableError("Nifty 50 market data is unavailable") from exc
    if history.empty or "Close" not in history.columns:
        raise PriceUnavailableError("Nifty 50 history is unavailable for this period")
    closes = [
        Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        for value in history["Close"].tolist()
    ]
    if any(not close.is_finite() or close <= 0 for close in closes):
        raise PriceUnavailableError("Nifty 50 history is malformed")
    return closes
