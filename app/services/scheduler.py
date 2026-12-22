"""Single-process APScheduler wiring for price alert checks."""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.database import SessionLocal
from app.models import User
from app.services.alerts import check_active_alerts
from app.services.portfolio import build_portfolio
from app.services.prices import PriceUnavailableError

_scheduler = BackgroundScheduler(timezone="UTC")


def _run_alert_check() -> None:
    with SessionLocal() as db:
        check_active_alerts(db)


def _capture_daily_portfolios() -> None:
    """Capture each account's portfolio around the regular-session close."""
    with SessionLocal() as db:
        user_ids = list(db.scalars(select(User.id)).all())
        db.commit()
        for user_id in user_ids:
            try:
                build_portfolio(db, user_id)
            except (SQLAlchemyError, LookupError, PriceUnavailableError):
                db.rollback()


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
    _scheduler.add_job(
        _capture_daily_portfolios,
        CronTrigger(day_of_week="mon-fri", hour=15, minute=30, timezone="Asia/Kolkata"),
        id="capture_daily_portfolios",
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
