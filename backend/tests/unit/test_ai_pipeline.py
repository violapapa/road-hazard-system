from pathlib import Path
from uuid import UUID, uuid4

from app.application.use_cases.ai_pipeline import ProcessVideoService
from app.domain.entities.hazard import HazardClass, PipelineConfig, ProcessingContext
from app.domain.enums import VideoStatus
from app.domain.interfaces.ai import (
    FrameData,
    IAIModel,
    IFrameExtractor,
    ITelemetryReaderFactory,
    ModelDetection,
)
from app.domain.interfaces.pipeline import IAIPipelineRepository
from app.domain.value_objects import BoundingBox


class FakeExtractor(IFrameExtractor):
    def extract(self, video_path: Path):
        del video_path
        yield FrameData(0, 0.0, object(), 100, 100)


class FakeModel(IAIModel):
    def detect(self, image: object) -> list[ModelDetection]:
        del image
        return [
            ModelDetection("pothole", 0.49, BoundingBox(0, 0, 100, 100)),
            ModelDetection("pothole", 0.90, BoundingBox(0, 0, 100, 100)),
        ]


class NoTelemetryFactory(ITelemetryReaderFactory):
    def open(self, path: Path):
        raise AssertionError(f"Telemetry should not be opened: {path}")


class FakeRepository(IAIPipelineRepository):
    def __init__(self) -> None:
        self.task_id = uuid4()
        self.statuses: list[VideoStatus] = []
        self.candidates = []
        self.commits = 0

    async def get_context(self, task_id: UUID):
        return ProcessingContext(
            task_id, uuid4(), "video.mp4", None, False, None, None, None
        )

    async def get_config(self):
        return PipelineConfig(0.5, 0.3, 0.6, 5.0)

    async def get_hazard_classes(self):
        return {"pothole": HazardClass(1, "pothole", 0.7)}

    async def set_status(self, task_id: UUID, status: VideoStatus) -> None:
        self.statuses.append(status)

    async def create_frame(
        self, task_id: UUID, frame_number: int, timestamp_seconds: float
    ):
        return uuid4()

    async def save_hazard(self, candidate, dedup_distance_m: float):
        self.candidates.append(candidate)
        return uuid4()

    async def complete(self, task_id: UUID) -> None:
        self.statuses.append(VideoStatus.COMPLETED)

    async def fail(self, task_id: UUID, message: str) -> None:
        raise AssertionError(message)

    async def schedule_retry(
        self, task_id: UUID, message: str, max_attempts: int
    ) -> UUID | None:
        raise AssertionError(message)

    async def notify_final_failure(self, task_id: UUID) -> None:
        raise AssertionError(str(task_id))

    async def commit(self) -> None:
        self.commits += 1


async def test_pipeline_filters_confidence_scores_and_saves_null_location() -> None:
    repository = FakeRepository()
    service = ProcessVideoService(
        repository, FakeExtractor(), FakeModel(), Path("storage"), NoTelemetryFactory()
    )

    result = await service.process(repository.task_id)

    assert repository.statuses == [
        VideoStatus.EXTRACTING,
        VideoStatus.INFERENCE,
        VideoStatus.COMPLETED,
    ]
    assert result.frames == 1
    assert result.detections == 1
    assert result.hazards_saved == 1
    assert repository.candidates[0].location is None
    assert repository.candidates[0].severity_score == 0.7
