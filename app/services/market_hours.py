"""NSE regular-session checks using Asia/Kolkata local time."""

from datetime import UTC, datetime, time
from zoneinfo import ZoneInfo

INDIA_TIMEZONE = ZoneInfo("Asia/Kolkata")
NSE_OPEN = time(9, 15)
NSE_CLOSE = time(15, 30)


def is_nse_session_open(
    now: datetime | None = None, *, demo_mode: bool = False
) -> bool:
    """Check weekdays and the NSE regular session window.

    Demo mode bypasses the weekday/time gate; trade execution still requires a
    fresh quote, which prevents a holiday/weekend trade from using an old close.
    """
    if demo_mode:
        return True
    current = now or datetime.now(UTC)
    if current.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    local = current.astimezone(INDIA_TIMEZONE)
    local_time = local.time().replace(tzinfo=None)
    return local.weekday() < 5 and NSE_OPEN <= local_time < NSE_CLOSE
