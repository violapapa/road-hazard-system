"""Phase D asynchronous infrastructure verification use cases."""

from app.domain.interfaces.task_queue import ITaskQueue
from app.domain.value_objects.task import TaskStatus


class DebugTaskService:
    def __init__(self, task_queue: ITaskQueue) -> None:
        self._task_queue = task_queue

    def publish_ping(self, value: int) -> str:
        return self._task_queue.enqueue_ping(value)

    def get_status(self, task_id: str) -> TaskStatus:
        return self._task_queue.get_status(task_id)
