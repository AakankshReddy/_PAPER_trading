"""Unit tests for quote normalization and freshness handling."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pandas as pd
import pytest

from app.services import prices


def test_normalize_symbol_uppercases_and_trims() -> None:
    assert prices.normalize_symbol("  tcs ") == "TCS"


@pytest.mark.parametrize("symbol", ["", "bad symbol", "../../etc", "a" * 33])
def test_normalize_symbol_rejects_invalid_symbols(symbol: str) -> None:
    with pytest.raises(prices.InvalidSymbolError):
        prices.normalize_symbol(symbol)


def test_latest_quote_uses_timestamped_close(monkeypatch: pytest.MonkeyPatch) -> None:
    observed_at = datetime.now(UTC) - timedelta(seconds=10)
    frame = pd.DataFrame(
        {"Close": [Decimal("123.456")]},
        index=pd.DatetimeIndex([observed_at]),
    )

    class FakeTicker:
        def __init__(self, ticker: str) -> None:
            assert ticker == "TCS.NS"

        def history(self, **kwargs: object) -> pd.DataFrame:
            assert kwargs["interval"] == "1m"
            return frame

    monkeypatch.setattr(prices.yf, "Ticker", FakeTicker)
    quote = prices.get_latest_quote("tcs", use_cache=False)

    assert quote.price == Decimal("123.46")
    assert quote.observed_at == observed_at
