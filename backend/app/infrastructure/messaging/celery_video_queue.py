"""Celery publisher for asynchronous video processing."""

from uuid import UUID

from kombu.exceptions import OperationalError as KombuOperationalError
from redis.exceptions import RedisError

from app.application.exceptions import TaskQueueUnavailableError
from app.domain.interfaces.media import IVideoProcessingQueue
from app.core.config import get_settings
from worker.celery_app import celery_app


class CeleryVideoProcessingQueue(IVideoProcessingQueue):
    def enqueue_video_processing(self, task_id: UUID) -> str:
        try:
            task_name = (
                "worker.tasks.process_video_task"
                if get_settings().ai_pipeline_mode == "real"
                else "worker.tasks.process_video_mock_task"
            )
            result = celery_app.send_task(
                task_name,
                args=(str(task_id),),
                task_id=str(task_id),
            )
        except (KombuOperationalError, RedisError, OSError) as exc:
            raise TaskQueueUnavailableError(
                "The video processing task could not be published."
            ) from exc
        return str(result.id)
