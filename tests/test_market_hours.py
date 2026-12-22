"""Tests for NSE session boundaries in India time."""

from datetime import UTC, datetime

from app.services.market_hours import is_nse_session_open


def test_regular_session_opens_and_closes_in_india_timezone() -> None:
    assert is_nse_session_open(datetime(2026, 12, 22, 3, 45, tzinfo=UTC))
    assert not is_nse_session_open(datetime(2026, 12, 22, 10, 1, tzinfo=UTC))


def test_regular_session_rejects_weekends_and_demo_mode_bypasses_time_gate() -> None:
    saturday = datetime(2026, 12, 26, 5, 0, tzinfo=UTC)

    assert not is_nse_session_open(saturday)
    assert is_nse_session_open(saturday, demo_mode=True)
