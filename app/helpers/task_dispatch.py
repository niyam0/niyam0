"""Enqueue Celery tasks, optionally falling back to inline execution if the broker is down."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.helpers.logger import get_logger

logger = get_logger(__name__)


def dispatch_celery_task(
    task: Any,
    *,
    queue: str = "default",
    inline: Callable[..., Any] | None = None,
    **kwargs: Any,
) -> bool:
    """Try ``task.apply_async``; on broker error run ``inline(**kwargs)`` if given. True if queued."""
    try:
        task.apply_async(kwargs=kwargs, queue=queue)
        return True
    except Exception:
        logger.warning("Could not enqueue Celery task %s", getattr(task, "name", task), exc_info=True)
        if inline is not None:
            try:
                inline(**kwargs)
            except Exception:
                logger.exception("Inline fallback failed for %s", getattr(task, "name", task))
        return False
