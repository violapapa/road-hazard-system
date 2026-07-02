from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from app.domain.entities.hazard import HazardCandidate, ProcessingContext
from app.domain.enums import VideoStatus
from app.domain.interfaces.ai import (
    IAIModel,
    IFrameExtractor,
    ITelemetryReader,
    ITelemetryReaderFactory,
)
from app.domain.interfaces.pipeline import IAIPipelineRepository
from app.domain.services import CoordinateTransformer, SeverityCalculator


@dataclass(frozen=True, slots=True)
class PipelineResult:
    frames: int
    detections: int
    hazards_saved: int
    duplicates_discarded: int


class ProcessVideoService:
    def __init__(
        self,
        repository: IAIPipelineRepository,
        extractor: IFrameExtractor,
        model: IAIModel,
        storage_root: Path,
        telemetry_factory: ITelemetryReaderFactory,
    ) -> None:
        self.repository = repository
        self.extractor = extractor
        self.model = model
        self.storage_root = storage_root
        self.telemetry_factory = telemetry_factory

    async def process(self, task_id: UUID) -> PipelineResult:
        context = await self.repository.get_context(task_id)
        if context is None:
            raise LookupError(f"Processing task not found: {task_id}")
        config = await self.repository.get_config()
        classes = await self.repository.get_hazard_classes()
        calculator = SeverityCalculator(
            config.severity_low_max, config.severity_medium_max
        )
        telemetry = (
            self.telemetry_factory.open(self.storage_root / context.telemetry_file_path)
            if context.has_gps and context.telemetry_file_path
            else None
        )
        await self.repository.set_status(task_id, VideoStatus.EXTRACTING)
        await self.repository.commit()
        frames = detections = saved = duplicates = 0
        for frame in self.extractor.extract(
            self.storage_root / context.video_file_path
        ):
            if frames == 0:
                await self.repository.set_status(task_id, VideoStatus.INFERENCE)
            frame_id = await self.repository.create_frame(
                task_id, frame.frame_number, frame.timestamp_seconds
            )
            for detection in self.model.detect(frame.image):
                if detection.confidence < config.confidence_threshold:
                    continue
                hazard_class = classes.get(detection.class_code)
                if hazard_class is None:
                    continue
                detections += 1
                severity = calculator.calculate(
                    detection.bounding_box,
                    frame.width,
                    frame.height,
                    hazard_class.weight,
                )
                location = self._location(
                    context,
                    telemetry,
                    frame.timestamp_seconds,
                    detection.bounding_box,
                    frame.width,
                    frame.height,
                )
                hazard_id = await self.repository.save_hazard(
                    HazardCandidate(
                        frame_id,
                        task_id,
                        hazard_class.id,
                        detection.confidence,
                        detection.bounding_box,
                        severity.score,
                        severity.level,
                        location,
                    ),
                    config.hazard_dedup_distance_m,
                )
                if hazard_id is None:
                    duplicates += 1
                else:
                    saved += 1
            await self.repository.commit()
            frames += 1
        if frames == 0:
            raise ValueError("No frames were extracted from the uploaded video.")
        await self.repository.complete(task_id)
        await self.repository.commit()
        return PipelineResult(frames, detections, saved, duplicates)

    @staticmethod
    def _location(
        context: ProcessingContext,
        telemetry: ITelemetryReader | None,
        seconds: float,
        box,
        width: int,
        height: int,
    ):
        parameters = (
            context.camera_height_m,
            context.camera_tilt_deg,
            context.camera_horizontal_fov_deg,
        )
        if telemetry is None or any(value is None for value in parameters):
            return None
        previous, current = telemetry.pair_at(seconds)
        return CoordinateTransformer().transform(
            box=box,
            image_width=width,
            image_height=height,
            camera_height_m=context.camera_height_m,
            camera_tilt_deg=context.camera_tilt_deg,
            horizontal_fov_deg=context.camera_horizontal_fov_deg,
            previous_gps=previous,
            current_gps=current,
        )
