"""Media persistence, storage, and processing ports."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

from app.domain.entities.media import ProcessingTask, Vehicle, VideoUpload
from app.domain.value_objects.storage import StoredFile


class IUploadStream(Protocol):
    filename: str | None
    content_type: str | None

    async def read(self, size: int = -1) -> bytes: ...


class IFileStorage(ABC):
    @abstractmethod
    async def save_video(self, source: IUploadStream) -> StoredFile: ...

    @abstractmethod
    async def save_telemetry(self, source: IUploadStream) -> StoredFile: ...

    @abstractmethod
    async def delete(self, path: str) -> None: ...


class IVehicleRepository(ABC):
    @abstractmethod
    async def create(
        self,
        *,
        operator_id: UUID,
        plate_number: str,
        camera_mount_height_m: Decimal,
        camera_tilt_angle_deg: Decimal,
        camera_horizontal_fov_deg: Decimal,
    ) -> Vehicle: ...

    @abstractmethod
    async def get_owned(
        self, vehicle_id: UUID, operator_id: UUID
    ) -> Vehicle | None: ...

    @abstractmethod
    async def list_owned(self, operator_id: UUID) -> list[Vehicle]: ...

    @abstractmethod
    async def update(self, vehicle_id: UUID, changes: Mapping[str, Any]) -> Vehicle: ...

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...


class IVideoRepository(ABC):
    @abstractmethod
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
    ) -> tuple[VideoUpload, ProcessingTask]: ...

    @abstractmethod
    async def list_owned(
        self, operator_id: UUID, *, offset: int, limit: int
    ) -> tuple[list[VideoUpload], int]: ...

    @abstractmethod
    async def soft_delete(self, video_id: UUID, operator_id: UUID) -> bool: ...

    @abstractmethod
    async def mark_failed(self, task_id: UUID, message: str) -> None: ...

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...


class IVideoProcessingQueue(ABC):
    @abstractmethod
    def enqueue_video_processing(self, task_id: UUID) -> str: ...
