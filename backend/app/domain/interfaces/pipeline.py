from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.hazard import (
    HazardCandidate,
    HazardClass,
    PipelineConfig,
    ProcessingContext,
)
from app.domain.enums import VideoStatus


class IAIPipelineRepository(ABC):
    @abstractmethod
    async def get_context(self, task_id: UUID) -> ProcessingContext | None: ...

    @abstractmethod
    async def get_config(self) -> PipelineConfig: ...

    @abstractmethod
    async def get_hazard_classes(self) -> dict[str, HazardClass]: ...

    @abstractmethod
    async def set_status(self, task_id: UUID, status: VideoStatus) -> None: ...

    @abstractmethod
    async def create_frame(
        self, task_id: UUID, frame_number: int, timestamp_seconds: float
    ) -> UUID: ...

    @abstractmethod
    async def save_hazard(
        self, candidate: HazardCandidate, dedup_distance_m: float
    ) -> UUID | None: ...

    @abstractmethod
    async def complete(self, task_id: UUID) -> None: ...

    @abstractmethod
    async def fail(self, task_id: UUID, message: str) -> None: ...

    @abstractmethod
    async def schedule_retry(
        self, task_id: UUID, message: str, max_attempts: int
    ) -> UUID | None: ...

    @abstractmethod
    async def notify_final_failure(self, task_id: UUID) -> None: ...

    @abstractmethod
    async def commit(self) -> None: ...
