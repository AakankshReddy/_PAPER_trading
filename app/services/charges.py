"""INR charge calculations for simulated NSE delivery equity trades."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.config import get_settings

PAISE = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    """Round a monetary amount to paise using the project's fixed rule."""
    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class ChargeBreakdown:
    brokerage: Decimal
    stt: Decimal
    exchange_charges: Decimal
    sebi_charges: Decimal
    stamp_duty: Decimal
    gst: Decimal
    total: Decimal


def calculate_charges(side: str, gross_value: Decimal) -> ChargeBreakdown:
    """Calculate simulated statutory/exchange charges for a delivery trade.

    The default brokerage is zero because the platform does not represent a
    particular broker. Set BROKERAGE_PER_ORDER to simulate a broker tariff.
    """
    normalized_side = side.upper()
    if normalized_side not in {"BUY", "SELL"}:
        raise ValueError("side must be BUY or SELL")
    if gross_value <= 0:
        raise ValueError("gross_value must be positive")

    settings = get_settings()
    brokerage = money(settings.brokerage_per_order)
    stt = money(gross_value * settings.stt_delivery_rate)
    exchange_charges = money(gross_value * settings.nse_cash_rate)
    sebi_charges = money(gross_value * settings.sebi_turnover_rate)
    stamp_duty = (
        money(gross_value * settings.stamp_duty_buy_rate)
        if normalized_side == "BUY"
        else Decimal("0.00")
    )
    gst = money(
        (brokerage + exchange_charges + sebi_charges) * settings.gst_service_rate
    )
    total = money(brokerage + stt + exchange_charges + sebi_charges + stamp_duty + gst)
    return ChargeBreakdown(
        brokerage=brokerage,
        stt=stt,
        exchange_charges=exchange_charges,
        sebi_charges=sebi_charges,
        stamp_duty=stamp_duty,
        gst=gst,
        total=total,
    )
