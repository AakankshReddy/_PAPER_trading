"""Pure financial-rule tests for alert conditions and leaderboard returns."""

from decimal import Decimal

import pytest

from app.services.alerts import alert_is_triggered
from app.services.leaderboard import calculate_return_percent


@pytest.mark.parametrize(
    ("condition", "target", "price", "expected"),
    [
        ("ABOVE", "100.00", "100.00", True),
        ("ABOVE", "100.00", "99.99", False),
        ("BELOW", "100.00", "100.00", True),
        ("BELOW", "100.00", "100.01", False),
    ],
)
def test_alert_thresholds_are_inclusive(
    condition: str, target: str, price: str, expected: bool
) -> None:
    assert alert_is_triggered(condition, Decimal(target), Decimal(price)) is expected


def test_leaderboard_return_percent() -> None:
    assert calculate_return_percent(
        Decimal("110000.00"), Decimal("100000.00")
    ) == Decimal("10.00")
