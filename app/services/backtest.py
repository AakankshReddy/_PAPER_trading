"""Deterministic long-only moving-average crossover simulation."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

from app.config import get_settings
from app.services.charges import calculate_charges, money
from app.services.prices import (
    PriceBar,
    get_nifty_prices_between,
    get_prices_between,
    normalize_symbol,
)


@dataclass(frozen=True)
class SimulatedTrade:
    side: str
    quantity: int
    price: Decimal
    charges: Decimal
    executed_at: datetime


@dataclass(frozen=True)
class BacktestResult:
    symbol: str
    short_window: int
    long_window: int
    initial_equity: Decimal
    final_equity: Decimal
    total_return_percent: Decimal
    benchmark_return_percent: Decimal
    max_drawdown_percent: Decimal
    trades: list[SimulatedTrade]
    equity_curve: list[tuple[date, Decimal]]


def _moving_average(closes: list[Decimal], end_index: int, window: int) -> Decimal:
    values = closes[end_index - window + 1 : end_index + 1]
    return sum(values, Decimal(0)) / window


def _max_affordable_quantity(cash: Decimal, price: Decimal) -> int:
    """Find maximum whole shares whose all-in BUY cost fits available cash."""
    low, high = 0, int(cash // price)
    while low < high:
        quantity = (low + high + 1) // 2
        gross = money(price * quantity)
        total = money(gross + calculate_charges("BUY", gross).total)
        if total <= cash:
            low = quantity
        else:
            high = quantity - 1
    return low


def run_backtest(
    *,
    symbol: str,
    bars: list[PriceBar],
    short_window: int,
    long_window: int,
    benchmark_closes: list[Decimal],
    initial_equity: Decimal | None = None,
) -> BacktestResult:
    """Simulate signals at close and execute them at the next session close."""
    if short_window < 2 or long_window <= short_window:
        raise ValueError("Invalid moving-average windows")
    ordered_bars = sorted(bars, key=lambda bar: bar.observed_at)
    if len(ordered_bars) <= long_window:
        raise ValueError("Not enough price history for the requested windows")
    if len(benchmark_closes) < 2 or any(close <= 0 for close in benchmark_closes):
        raise ValueError("Not enough valid Nifty 50 benchmark history")

    capital = (
        initial_equity if initial_equity is not None else get_settings().initial_cash
    )
    if capital <= 0:
        raise ValueError("initial_equity must be positive")
    closes = [bar.close for bar in ordered_bars]
    cash = capital
    quantity = 0
    simulated_trades: list[SimulatedTrade] = []
    equity_curve: list[tuple[date, Decimal]] = [
        (ordered_bars[0].observed_at.date(), money(capital))
    ]

    for execution_index in range(1, len(ordered_bars)):
        signal_index = execution_index - 1
        if signal_index >= long_window - 1:
            short_average = _moving_average(closes, signal_index, short_window)
            long_average = _moving_average(closes, signal_index, long_window)
            execution_bar = ordered_bars[execution_index]
            # Signals use completed close bars; fill at the next session open.
            execution_price = execution_bar.open

            if short_average > long_average and quantity == 0:
                buy_quantity = _max_affordable_quantity(cash, execution_price)
                if buy_quantity > 0:
                    gross = money(execution_price * buy_quantity)
                    charges = calculate_charges("BUY", gross)
                    total_cost = money(gross + charges.total)
                    quantity = buy_quantity
                    cash = money(cash - total_cost)
                    simulated_trades.append(
                        SimulatedTrade(
                            "BUY",
                            quantity,
                            execution_price,
                            charges.total,
                            execution_bar.observed_at,
                        )
                    )
            elif short_average <= long_average and quantity > 0:
                gross = money(execution_price * quantity)
                charges = calculate_charges("SELL", gross)
                cash = money(cash + gross - charges.total)
                simulated_trades.append(
                    SimulatedTrade(
                        "SELL",
                        quantity,
                        execution_price,
                        charges.total,
                        execution_bar.observed_at,
                    )
                )
                quantity = 0

        equity = money(cash + ordered_bars[execution_index].close * quantity)
        equity_curve.append((ordered_bars[execution_index].observed_at.date(), equity))

    peak = Decimal(0)
    max_drawdown = Decimal(0)
    for _, equity in equity_curve:
        peak = max(peak, equity)
        if peak > 0:
            drawdown = (equity - peak) / peak * Decimal(100)
            max_drawdown = min(max_drawdown, drawdown)

    final_equity = equity_curve[-1][1]
    total_return = ((final_equity - capital) / capital * Decimal(100)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    benchmark = (
        (benchmark_closes[-1] - benchmark_closes[0])
        / benchmark_closes[0]
        * Decimal(100)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return BacktestResult(
        symbol=normalize_symbol(symbol),
        short_window=short_window,
        long_window=long_window,
        initial_equity=money(capital),
        final_equity=final_equity,
        total_return_percent=total_return,
        benchmark_return_percent=benchmark,
        max_drawdown_percent=max_drawdown.quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        ),
        trades=simulated_trades,
        equity_curve=equity_curve,
    )


def run_historical_backtest(
    *,
    symbol: str,
    start_date: date,
    end_date: date,
    short_window: int,
    long_window: int,
) -> BacktestResult:
    """Fetch adjusted history and run a deterministic simulated backtest."""
    bars = get_prices_between(symbol, start_date, end_date)
    benchmark_closes = get_nifty_prices_between(start_date, end_date)
    return run_backtest(
        symbol=symbol,
        bars=bars,
        short_window=short_window,
        long_window=long_window,
        benchmark_closes=benchmark_closes,
    )
