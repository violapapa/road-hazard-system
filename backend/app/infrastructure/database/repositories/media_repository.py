"""SQLAlchemy repositories for vehicles and uploaded media."""

from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.exceptions import ConflictError
from app.domain.entities.media import ProcessingTask, Vehicle, VideoUpload
from app.domain.enums import VideoStatus
from app.domain.interfaces.media import IVehicleRepository, IVideoRepository
from app.infrastructure.database.models import (
    ProcessingTaskModel,
    VehicleModel,
    VideoUploadModel,
)


class VehicleRepository(IVehicleRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        operator_id: UUID,
        plate_number: str,
        camera_mount_height_m: Decimal,
        camera_tilt_angle_deg: Decimal,
        camera_horizontal_fov_deg: Decimal,
    ) -> Vehicle:
        model = VehicleModel(
            operator_id=operator_id,
            plate_number=plate_number,
            camera_mount_height_m=camera_mount_height_m,
            camera_tilt_angle_deg=camera_tilt_angle_deg,
            camera_horizontal_fov_deg=camera_horizontal_fov_deg,
        )
        self._session.add(model)
        await self._flush_plate_conflict()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def get_owned(self, vehicle_id: UUID, operator_id: UUID) -> Vehicle | None:
        model = await self._session.scalar(
            select(VehicleModel).where(
                VehicleModel.id == vehicle_id,
                VehicleModel.operator_id == operator_id,
            )
        )
        return self._to_entity(model) if model else None

    async def list_owned(self, operator_id: UUID) -> list[Vehicle]:
        models = (
            await self._session.scalars(
                select(VehicleModel)
                .where(VehicleModel.operator_id == operator_id)
                .order_by(VehicleModel.created_at.desc())
            )
        ).all()
        return [self._to_entity(model) for model in models]

    async def update(self, vehicle_id: UUID, changes: Mapping[str, Any]) -> Vehicle:
        model = await self._session.get(VehicleModel, vehicle_id)
        if model is None:
            raise RuntimeError("Vehicle disappeared during update.")
        for field, value in changes.items():
            setattr(model, field, value)
        await self._flush_plate_conflict()
        return self._to_entity(model)

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    async def _flush_plate_conflict(self) -> None:
        try:
            await self._session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "A vehicle with this plate number already exists."
            ) from exc

    @staticmethod
    def _to_entity(model: VehicleModel) -> Vehicle:
        return Vehicle(
            id=model.id,
            operator_id=model.operator_id,
            plate_number=model.plate_number,
            camera_mount_height_m=model.camera_mount_height_m,
            camera_tilt_angle_deg=model.camera_tilt_angle_deg,
            camera_horizontal_fov_deg=model.camera_horizontal_fov_deg,
            is_active=model.is_active,
            created_at=model.created_at,
        )


class VideoRepository(IVideoRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_upload_with_task(
        self,
        *,
        operator_id: UUID,
        vehicle_id: UUID | None,
        video_file_path: str,
        telemetry_file_path: str | None,
        original_filename: str,
        file_size_bytes: int,
        has_gps: bool,
    ) -> tuple[VideoUpload, ProcessingTask]:
        upload = VideoUploadModel(
            operator_id=operator_id,
            vehicle_id=vehicle_id,
            video_file_path=video_file_path,
            telemetry_file_path=telemetry_file_path,
            original_filename=original_filename,
            file_size_bytes=file_size_bytes,
            has_gps=has_gps,
            current_status=VideoStatus.PENDING,
        )
        self._session.add(upload)
        await self._session.flush()
        task = ProcessingTaskModel(
            video_upload_id=upload.id,
            attempt_number=1,
            is_active=True,
            status=VideoStatus.PENDING,
        )
        self._session.add(task)
        await self._session.flush()
        await self._session.refresh(upload)
        await self._session.refresh(task)
        return self._upload_entity(upload), self._task_entity(task)

    async def list_owned(
        self, operator_id: UUID, *, offset: int, limit: int
    ) -> tuple[list[VideoUpload], int]:
        filters = (
            VideoUploadModel.operator_id == operator_id,
            VideoUploadModel.is_deleted.is_(False),
        )
        total = await self._session.scalar(
            select(func.count()).select_from(VideoUploadModel).where(*filters)
        )
        models = (
            await self._session.scalars(
                select(VideoUploadModel)
                .where(*filters)
                .order_by(VideoUploadModel.uploaded_at.desc())
                .offset(offset)
                .limit(limit)
            )
        ).all()
        return [self._upload_entity(model) for model in models], int(total or 0)

    async def soft_delete(self, video_id: UUID, operator_id: UUID) -> bool:
        model = await self._session.scalar(
            select(VideoUploadModel).where(
                VideoUploadModel.id == video_id,
                VideoUploadModel.operator_id == operator_id,
                VideoUploadModel.is_deleted.is_(False),
            )
        )
        if model is None:
            return False
        model.is_deleted = True
        model.deleted_at = datetime.now(UTC)
        await self._session.flush()
        return True

    async def mark_failed(self, task_id: UUID, message: str) -> None:
        task = await self._session.get(ProcessingTaskModel, task_id)
        if task is None:
            return
        task.status = VideoStatus.FAILED
        task.is_active = False
        task.completed_at = datetime.now(UTC)
        task.error_message = message[:4000]
        upload = await self._session.get(VideoUploadModel, task.video_upload_id)
        if upload is not None:
            upload.current_status = VideoStatus.FAILED
        await self._session.flush()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    @staticmethod
    def _upload_entity(model: VideoUploadModel) -> VideoUpload:
        return VideoUpload(
            id=model.id,
            operator_id=model.operator_id,
            vehicle_id=model.vehicle_id,
            video_file_path=model.video_file_path,
            telemetry_file_path=model.telemetry_file_path,
            original_filename=model.original_filename,
            file_size_bytes=model.file_size_bytes,
            has_gps=model.has_gps,
            current_status=model.current_status,
            is_deleted=model.is_deleted,
            deleted_at=model.deleted_at,
            uploaded_at=model.uploaded_at,
        )

    @staticmethod
    def _task_entity(model: ProcessingTaskModel) -> ProcessingTask:
        return ProcessingTask(
            id=model.id,
            video_upload_id=model.video_upload_id,
            attempt_number=model.attempt_number,
            is_active=model.is_active,
            status=model.status,
            started_at=model.started_at,
            completed_at=model.completed_at,
            error_message=model.error_message,
            created_at=model.created_at,
        )
