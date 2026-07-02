"""Asynchronous task queue port."""

from abc import ABC, abstractmethod

from app.domain.value_objects.task import TaskStatus


class ITaskQueue(ABC):
    @abstractmethod
    def enqueue_ping(self, value: int) -> str:
        """Publish the Phase D verification task and return its identifier."""

    @abstractmethod
    def get_status(self, task_id: str) -> TaskStatus:
        """Read current task state and any completed result."""
