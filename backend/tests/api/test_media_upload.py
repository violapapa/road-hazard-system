from pathlib import Path
from uuid import UUID

from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services import FileValidator
from app.domain.enums import UserRole
from app.domain.interfaces.media import IVideoProcessingQueue
from app.infrastructure.database.models import VideoUploadModel
from app.infrastructure.storage import LocalFileStorage
from app.presentation.api.v1.routers.media import (
    get_file_storage,
    get_video_processing_queue,
)
from tests.api.test_auth_rbac import create_user, login


class RecordingVideoQueue(IVideoProcessingQueue):
    def __init__(self) -> None:
        self.task_ids: list[UUID] = []

    def enqueue_video_processing(self, task_id: UUID) -> str:
        self.task_ids.append(task_id)
        return str(task_id)


async def test_operator_upload_history_and_soft_delete(
    application: FastAPI,
    client: AsyncClient,
    db_session: AsyncSession,
    tmp_path: Path,
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    token = await login(client, operator)
    headers = {"Authorization": f"Bearer {token}"}
    queue = RecordingVideoQueue()
    storage = LocalFileStorage(
        tmp_path,
        FileValidator(500 * 1024 * 1024, 50 * 1024 * 1024),
        chunk_size=64,
    )
    application.dependency_overrides[get_video_processing_queue] = lambda: queue
    application.dependency_overrides[get_file_storage] = lambda: storage

    vehicle = await client.post(
        "/api/v1/vehicles",
        headers=headers,
        json={
            "plate_number": "ab 123 cd",
            "camera_mount_height_m": "1.45",
            "camera_tilt_angle_deg": "-12.50",
            "camera_horizontal_fov_deg": "90.00",
        },
    )
    assert vehicle.status_code == 201, vehicle.text
    assert vehicle.json()["plate_number"] == "AB 123 CD"

    mp4 = b"\x00\x00\x00\x18ftypmp42" + b"dashcam-content"
    uploaded = await client.post(
        "/api/v1/videos/upload",
        headers=headers,
        data={"vehicle_id": vehicle.json()["id"]},
        files={"video": ("route.mp4", mp4, "video/mp4")},
    )

    assert uploaded.status_code == 202, uploaded.text
    body = uploaded.json()
    assert body["current_status"] == "PENDING"
    assert body["has_gps"] is False
    assert "not be geolocated" in body["warning"]
    assert queue.task_ids == [UUID(body["processing_task_id"])]

    history = await client.get("/api/v1/videos/me", headers=headers)
    assert history.status_code == 200
    assert history.json()["total"] == 1

    deleted = await client.delete(f"/api/v1/videos/{body['id']}", headers=headers)
    assert deleted.status_code == 204
    history_after = await client.get("/api/v1/videos/me", headers=headers)
    assert history_after.json()["total"] == 0

    db_session.expire_all()
    persisted = await db_session.scalar(
        select(VideoUploadModel).where(VideoUploadModel.id == UUID(body["id"]))
    )
    assert persisted is not None
    assert persisted.is_deleted is True
    assert persisted.deleted_at is not None
    assert (tmp_path / persisted.video_file_path).exists()


async def test_planner_cannot_upload_and_invalid_mp4_is_rejected(
    application: FastAPI,
    client: AsyncClient,
    db_session: AsyncSession,
    tmp_path: Path,
) -> None:
    planner = await create_user(db_session, UserRole.PLANNER)
    operator = await create_user(db_session, UserRole.OPERATOR)
    planner_token = await login(client, planner)
    operator_token = await login(client, operator)
    application.dependency_overrides[get_video_processing_queue] = RecordingVideoQueue
    application.dependency_overrides[get_file_storage] = lambda: LocalFileStorage(
        tmp_path,
        FileValidator(500 * 1024 * 1024, 50 * 1024 * 1024),
        chunk_size=64,
    )
    files = {"video": ("route.mp4", b"not-mp4", "video/mp4")}

    forbidden = await client.post(
        "/api/v1/videos/upload",
        headers={"Authorization": f"Bearer {planner_token}"},
        files=files,
    )
    invalid = await client.post(
        "/api/v1/videos/upload",
        headers={"Authorization": f"Bearer {operator_token}"},
        files=files,
    )

    assert forbidden.status_code == 403
    assert invalid.status_code == 400
