"""Example periodic job (scheduled in config/schedule.py)."""

from datetime import datetime, timezone

from app.helpers.logger import get_logger
from config.celery import celery_app

logger = get_logger(__name__)


@celery_app.task(name="niyam0.heartbeat")
def heartbeat() -> str:
    now = datetime.now(timezone.utc).isoformat()
    logger.info("Beat heartbeat %s", now)
    return now
