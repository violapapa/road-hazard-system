"""Vehicle registration and SD-01 upload orchestration."""

from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

from app.application.exceptions import (
    ConflictError,
    InvalidOperationError,
    NotFoundError,
    TaskQueueUnavailableError,
)
from app.domain.entities.media import ProcessingTask, Vehicle, VideoUpload
from app.domain.interfaces.media import (
    IFileStorage,
    IUploadStream,
    IVehicleRepository,
    IVideoProcessingQueue,
    IVideoRepository,
)

NO_GPS_WARNING = (
    "No GPX telemetry was supplied. Detected hazards will not be geolocated "
    "or shown on the heatmap."
)


class VehicleService:
    def __init__(self, repository: IVehicleRepository) -> None:
        self._repository = repository

    async def create(
        self,
        *,
        operator_id: UUID,
        plate_number: str,
        camera_mount_height_m: Decimal,
        camera_tilt_angle_deg: Decimal,
        camera_horizontal_fov_deg: Decimal,
    ) -> Vehicle:
        try:
            vehicle = await self._repository.create(
                operator_id=operator_id,
                plate_number=plate_number,
                camera_mount_height_m=camera_mount_height_m,
                camera_tilt_angle_deg=camera_tilt_angle_deg,
                camera_horizontal_fov_deg=camera_horizontal_fov_deg,
            )
            await self._repository.commit()
            return vehicle
        except ConflictError:
            await self._repository.rollback()
            raise

    async def list_owned(self, operator_id: UUID) -> list[Vehicle]:
        return await self._repository.list_owned(operator_id)

    async def update_owned(
        self, operator_id: UUID, vehicle_id: UUID, changes: Mapping[str, Any]
    ) -> Vehicle:
        if await self._repository.get_owned(vehicle_id, operator_id) is None:
            raise NotFoundError("Vehicle not found.")
        try:
            vehicle = await self._repository.update(vehicle_id, changes)
            await self._repository.commit()
            return vehicle
        except ConflictError:
            await self._repository.rollback()
            raise


class VideoService:
    def __init__(
        self,
        repository: IVideoRepository,
        vehicle_repository: IVehicleRepository,
        storage: IFileStorage,
        processing_queue: IVideoProcessingQueue,
    ) -> None:
        self._repository = repository
        self._vehicle_repository = vehicle_repository
        self._storage = storage
        self._processing_queue = processing_queue

    async def upload(
        self,
        *,
        operator_id: UUID,
        video_source: IUploadStream,
        telemetry_source: IUploadStream | None,
        vehicle_id: UUID | None,
    ) -> tuple[VideoUpload, ProcessingTask, str | None]:
        if vehicle_id is not None:
            vehicle = await self._vehicle_repository.get_owned(vehicle_id, operator_id)
            if vehicle is None:
                raise NotFoundError("Vehicle not found.")
            if not vehicle.is_active:
                raise InvalidOperationError("The selected vehicle is inactive.")

        stored_video = await self._storage.save_video(video_source)
        stored_telemetry = None
        try:
            if telemetry_source is not None:
                stored_telemetry = await self._storage.save_telemetry(telemetry_source)
            upload, task = await self._repository.create_upload_with_task(
                operator_id=operator_id,
                vehicle_id=vehicle_id,
                video_file_path=stored_video.path,
                telemetry_file_path=(
                    stored_telemetry.path if stored_telemetry is not None else None
                ),
                original_filename=Path(video_source.filename or "video.mp4").name,
                file_size_bytes=stored_video.size_bytes,
                has_gps=stored_telemetry is not None,
            )
            await self._repository.commit()
        except Exception:
            await self._repository.rollback()
            await self._storage.delete(stored_video.path)
            if stored_telemetry is not None:
                await self._storage.delete(stored_telemetry.path)
            raise

        try:
            self._processing_queue.enqueue_video_processing(task.id)
        except TaskQueueUnavailableError:
            await self._repository.mark_failed(
                task.id, "The processing task could not be published to the broker."
            )
            await self._repository.commit()
            raise
        return upload, task, None if upload.has_gps else NO_GPS_WARNING

    async def list_owned(
        self, operator_id: UUID, *, offset: int, limit: int
    ) -> tuple[list[VideoUpload], int]:
        return await self._repository.list_owned(
            operator_id, offset=offset, limit=limit
        )

    async def soft_delete(self, operator_id: UUID, video_id: UUID) -> None:
        if not await self._repository.soft_delete(video_id, operator_id):
            raise NotFoundError("Video upload not found.")
        await self._repository.commit()
