"""
Centralized periodic jobs (Celery Beat).

Rules:
  - List every repeating task here only; do not scatter crontab() elsewhere.
  - Each job is a @celery_app.task with a stable name="niyam0.<task_name>" in app/jobs/.
  - Beat process: ``python manage.py scheduler`` (or ``celery -A config.celery beat``).

How to add a job:
  1. Create ``app/jobs/my_task_job.py`` and register ``name="niyam0.my_task"``.
  2. Add an entry below using ``beat_entry(...)``.
  3. Restart Beat.
"""

from __future__ import annotations

from typing import Any

from celery.schedules import crontab


def beat_entry(*, task: str, schedule: Any, queue: str = "default", **task_options: Any) -> dict[str, Any]:
    """One Beat row: task name, Celery schedule object, worker queue."""
    opts: dict[str, Any] = {"queue": queue}
    opts.update(task_options)
    return {"task": task, "schedule": schedule, "options": opts}


_MAINTENANCE_JOBS = {
    "cleanup-heartbeat-hourly": beat_entry(
        task="niyam0.heartbeat",
        schedule=crontab(minute=0),
        queue="low_priority",
    ),
}

CELERY_BEAT_SCHEDULE: dict[str, dict[str, Any]] = {**_MAINTENANCE_JOBS}
SCHEDULE = CELERY_BEAT_SCHEDULE
