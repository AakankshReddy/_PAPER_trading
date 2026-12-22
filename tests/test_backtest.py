"""Deterministic tests for crossover timing and backtest results."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.services.backtest import run_backtest
from app.services.prices import PriceBar


def _bars(closes: list[str], opens: list[str] | None = None) -> list[PriceBar]:
    start = datetime(2026, 1, 1, 10, tzinfo=UTC)
    opens = opens or closes
    return [
        PriceBar(
            observed_at=start + timedelta(days=index),
            open=Decimal(opens[index]),
            high=Decimal(close),
            low=Decimal(close),
            close=Decimal(close),
            volume=1000,
        )
        for index, close in enumerate(closes)
    ]


def test_crossovers_execute_on_the_next_bar_close() -> None:
    bars = _bars(
        ["10", "9", "8", "9", "10", "11", "10", "9", "8"],
        ["10", "9", "8", "9", "10", "10.50", "10", "9", "8.50"],
    )

    result = run_backtest(
        symbol="TCS",
        bars=bars,
        short_window=2,
        long_window=3,
        benchmark_closes=[Decimal(100), Decimal(105)],
        initial_equity=Decimal("10000.00"),
    )

    assert [trade.side for trade in result.trades] == ["BUY", "SELL"]
    assert result.trades[0].executed_at == bars[5].observed_at
    assert result.trades[0].price == Decimal("10.50")
    assert result.trades[1].executed_at == bars[8].observed_at
    assert result.trades[1].price == Decimal("8.50")
    assert result.benchmark_return_percent == Decimal("5.00")
    assert result.benchmark_return_percent == Decimal("5.00")
    assert result.benchmark_return_percent == Decimal("5.00")


def test_backtest_rejects_insufficient_history() -> None:
    bars = _bars(["10", "11", "12"])

    try:
        run_backtest(
            symbol="TCS",
            bars=bars,
            short_window=2,
            long_window=3,
            benchmark_closes=[Decimal(100), Decimal(105)],
            initial_equity=Decimal("10000.00"),
        )
    except ValueError as exc:
        assert "Not enough" in str(exc)
    else:
        raise AssertionError("expected insufficient history to be rejected")
