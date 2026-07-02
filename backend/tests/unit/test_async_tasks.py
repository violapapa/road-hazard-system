from app.application.use_cases.debug_tasks import DebugTaskService
from app.domain.interfaces.task_queue import ITaskQueue
from app.domain.value_objects.task import TaskStatus
from worker.tasks import ping_task


class RecordingTaskQueue(ITaskQueue):
    def __init__(self) -> None:
        self.value: int | None = None

    def enqueue_ping(self, value: int) -> str:
        self.value = value
        return "task-123"

    def get_status(self, task_id: str) -> TaskStatus:
        return TaskStatus(task_id=task_id, state="PENDING", ready=False)


def test_debug_task_service_uses_the_queue_port() -> None:
    queue = RecordingTaskQueue()
    service = DebugTaskService(queue)

    task_id = service.publish_ping(7)
    task_status = service.get_status(task_id)

    assert task_id == "task-123"
    assert queue.value == 7
    assert task_status.state == "PENDING"


def test_ping_task_waits_then_doubles_value(monkeypatch) -> None:
    waits: list[int] = []
    monkeypatch.setattr("worker.tasks.time.sleep", waits.append)

    assert ping_task.run(6) == 12
    assert waits == [3]
