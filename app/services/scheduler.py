"""Single-process APScheduler wiring for price alert checks."""

from apscheduler.schedulers.background import BackgroundScheduler

from app.config import get_settings
from app.database import SessionLocal
from app.services.alerts import check_active_alerts

_scheduler = BackgroundScheduler(timezone="UTC")


def _run_alert_check() -> None:
    with SessionLocal() as db:
        check_active_alerts(db)


def start_scheduler() -> bool:
    """Start the configured scheduler once; return whether it was started."""
    settings = get_settings()
    if not settings.scheduler_enabled or _scheduler.running:
        return False
    _scheduler.add_job(
        _run_alert_check,
        "interval",
        seconds=settings.alert_poll_interval_seconds,
        id="check_price_alerts",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    return True


def stop_scheduler() -> None:
    """Stop the scheduler if it is running."""
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
