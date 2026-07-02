"""Celery/Redis implementation of the asynchronous task queue port."""

from celery.result import AsyncResult
from kombu.exceptions import OperationalError as KombuOperationalError
from redis.exceptions import RedisError

from app.application.exceptions import TaskQueueUnavailableError
from app.domain.interfaces.task_queue import ITaskQueue
from app.domain.value_objects.task import TaskStatus
from worker.celery_app import celery_app


class CeleryTaskQueue(ITaskQueue):
    def enqueue_ping(self, value: int) -> str:
        try:
            task = celery_app.send_task("worker.tasks.ping_task", args=(value,))
        except (KombuOperationalError, RedisError, OSError) as exc:
            raise TaskQueueUnavailableError(
                "The asynchronous task broker is unavailable."
            ) from exc
        return str(task.id)

    def get_status(self, task_id: str) -> TaskStatus:
        try:
            task = AsyncResult(task_id, app=celery_app)
            state = task.state
            ready = task.ready()
            raw_result = task.result if state == "SUCCESS" else None
        except (KombuOperationalError, RedisError, OSError) as exc:
            raise TaskQueueUnavailableError(
                "The asynchronous result backend is unavailable."
            ) from exc

        successful: bool | None = None
        result: int | None = None
        error: str | None = None
        if state == "SUCCESS":
            successful = True
            if isinstance(raw_result, int) and not isinstance(raw_result, bool):
                result = raw_result
        elif state in {"FAILURE", "REVOKED"}:
            successful = False
            error = "The background task did not complete successfully."

        return TaskStatus(
            task_id=task_id,
            state=state,
            ready=ready,
            successful=successful,
            result=result,
            error=error,
        )
