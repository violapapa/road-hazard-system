"""Asynchronous task API contracts."""

from pydantic import BaseModel

from app.domain.value_objects.task import TaskStatus


class TaskAcceptedResponse(BaseModel):
    task_id: str
    status_url: str


class TaskStatusResponse(BaseModel):
    task_id: str
    state: str
    ready: bool
    successful: bool | None
    result: int | None
    error: str | None

    @classmethod
    def from_value(cls, task: TaskStatus) -> "TaskStatusResponse":
        return cls(
            task_id=task.task_id,
            state=task.state,
            ready=task.ready,
            successful=task.successful,
            result=task.result,
            error=task.error,
        )
