"""Jobs run synchronously (no broker needed)."""

from app.jobs.heartbeat_job import heartbeat
from config.schedule import CELERY_BEAT_SCHEDULE


def test_heartbeat_runs():
    assert heartbeat.apply().get()


def test_beat_tasks_are_registered():
    from config.celery import celery_app

    for entry in CELERY_BEAT_SCHEDULE.values():
        assert entry["task"] in celery_app.tasks
