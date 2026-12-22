"""Unit tests for fee and weighted-average financial calculations."""

from decimal import Decimal
from types import SimpleNamespace

from app.services import charges
from app.services.trading import calculate_average_cost


def test_buy_charge_breakdown_uses_buyer_stamp_duty(monkeypatch) -> None:
    monkeypatch.setattr(
        charges,
        "get_settings",
        lambda: SimpleNamespace(
            brokerage_per_order=Decimal("0.00"),
            stt_delivery_rate=Decimal("0.001"),
            nse_cash_rate=Decimal("0.0000307"),
            sebi_turnover_rate=Decimal("0.000001"),
            stamp_duty_buy_rate=Decimal("0.00015"),
            gst_service_rate=Decimal("0.18"),
        ),
    )

    result = charges.calculate_charges("BUY", Decimal("10000.00"))

    assert result.stt == Decimal("10.00")
    assert result.stamp_duty == Decimal("1.50")
    assert result.exchange_charges == Decimal("0.31")
    assert result.sebi_charges == Decimal("0.01")
    assert result.gst == Decimal("0.06")
    assert result.total == Decimal("11.88")


def test_sell_charge_breakdown_has_no_stamp_duty(monkeypatch) -> None:
    monkeypatch.setattr(
        charges,
        "get_settings",
        lambda: SimpleNamespace(
            brokerage_per_order=Decimal("0.00"),
            stt_delivery_rate=Decimal("0.001"),
            nse_cash_rate=Decimal("0.0000307"),
            sebi_turnover_rate=Decimal("0.000001"),
            stamp_duty_buy_rate=Decimal("0.00015"),
            gst_service_rate=Decimal("0.18"),
        ),
    )

    result = charges.calculate_charges("SELL", Decimal("10000.00"))

    assert result.stamp_duty == Decimal("0.00")
    assert result.total == Decimal("10.38")


def test_weighted_average_cost_includes_new_buy_charges() -> None:
    average = calculate_average_cost(
        old_quantity=2,
        old_average=Decimal("100.00000000"),
        added_quantity=1,
        execution_price=Decimal("110.00"),
        buy_charges=Decimal("1.20"),
    )

    assert average == Decimal("103.73333333")
