"""Technology-neutral asynchronous task state."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TaskStatus:
    task_id: str
    state: str
    ready: bool
    successful: bool | None = None
    result: int | None = None
    error: str | None = None
