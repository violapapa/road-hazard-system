"""Phase D endpoints for verifying the asynchronous task skeleton."""

from functools import lru_cache
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, status

from app.application.dto.tasks import TaskAcceptedResponse, TaskStatusResponse
from app.application.use_cases.debug_tasks import DebugTaskService
from app.infrastructure.messaging import CeleryTaskQueue

router = APIRouter(prefix="/debug", tags=["Asynchronous infrastructure"])


@lru_cache
def get_task_queue() -> CeleryTaskQueue:
    return CeleryTaskQueue()


def get_debug_task_service(
    task_queue: Annotated[CeleryTaskQueue, Depends(get_task_queue)],
) -> DebugTaskService:
    return DebugTaskService(task_queue)


@router.post(
    "/ping/{value}",
    response_model=TaskAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def publish_ping(
    value: Annotated[int, Path(ge=-1_000_000, le=1_000_000)],
    service: Annotated[DebugTaskService, Depends(get_debug_task_service)],
) -> TaskAcceptedResponse:
    task_id = service.publish_ping(value)
    return TaskAcceptedResponse(
        task_id=task_id,
        status_url=f"/debug/status/{task_id}",
    )


@router.get("/status/{task_id}", response_model=TaskStatusResponse)
def get_task_status(
    task_id: UUID,
    service: Annotated[DebugTaskService, Depends(get_debug_task_service)],
) -> TaskStatusResponse:
    task = service.get_status(str(task_id))
    return TaskStatusResponse.from_value(task)
