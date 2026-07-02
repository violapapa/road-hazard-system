from uuid import UUID, uuid4

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.application.exceptions import TaskQueueUnavailableError
from app.domain.interfaces.task_queue import ITaskQueue
from app.domain.value_objects.task import TaskStatus
from app.presentation.api.debug import get_task_queue


class FakeTaskQueue(ITaskQueue):
    def __init__(self) -> None:
        self.task_id = str(uuid4())
        self.published_value: int | None = None

    def enqueue_ping(self, value: int) -> str:
        self.published_value = value
        return self.task_id

    def get_status(self, task_id: str) -> TaskStatus:
        return TaskStatus(
            task_id=task_id,
            state="SUCCESS",
            ready=True,
            successful=True,
            result=42,
        )


class UnavailableTaskQueue(FakeTaskQueue):
    def enqueue_ping(self, value: int) -> str:
        del value
        raise TaskQueueUnavailableError("The asynchronous task broker is unavailable.")


async def test_publish_and_read_ping_task_status(
    application: FastAPI,
) -> None:
    queue = FakeTaskQueue()
    application.dependency_overrides[get_task_queue] = lambda: queue
    async with AsyncClient(
        transport=ASGITransport(app=application), base_url="http://test"
    ) as client:
        published = await client.post("/debug/ping/21")
        status = await client.get(f"/debug/status/{queue.task_id}")

    assert published.status_code == 202
    assert UUID(published.json()["task_id"]) == UUID(queue.task_id)
    assert published.json()["status_url"] == f"/debug/status/{queue.task_id}"
    assert queue.published_value == 21
    assert status.status_code == 200
    assert status.json() == {
        "task_id": queue.task_id,
        "state": "SUCCESS",
        "ready": True,
        "successful": True,
        "result": 42,
        "error": None,
    }


async def test_debug_task_validation_and_unavailable_broker(
    application: FastAPI,
) -> None:
    application.dependency_overrides[get_task_queue] = UnavailableTaskQueue
    async with AsyncClient(
        transport=ASGITransport(app=application), base_url="http://test"
    ) as client:
        invalid_value = await client.post("/debug/ping/1000001")
        invalid_id = await client.get("/debug/status/not-a-uuid")
        unavailable = await client.post("/debug/ping/2")

    assert invalid_value.status_code == 422
    assert invalid_id.status_code == 422
    assert unavailable.status_code == 503
    assert unavailable.headers["retry-after"] == "3"
