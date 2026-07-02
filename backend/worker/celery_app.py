"""Celery process composition root."""

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "road_hazard_system",
    broker=str(settings.celery_broker_url),
    backend=str(settings.celery_result_backend),
    include=["worker.tasks"],
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    enable_utc=True,
    timezone="UTC",
    task_track_started=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_connection_timeout=2,
    result_expires=settings.celery_result_expires_seconds,
    task_send_sent_event=True,
    worker_send_task_events=True,
    beat_schedule={
        "apply-video-retention-daily": {
            "task": "worker.tasks.apply_video_retention_task",
            "schedule": 86400.0,
        }
    },
)
