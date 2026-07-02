from dataclasses import dataclass
from uuid import UUID

from app.domain.enums import SeverityLevel
from app.domain.value_objects import BoundingBox, GeoPoint


@dataclass(frozen=True, slots=True)
class HazardClass:
    id: int
    code: str
    weight: float


@dataclass(frozen=True, slots=True)
class PipelineConfig:
    confidence_threshold: float
    severity_low_max: float
    severity_medium_max: float
    hazard_dedup_distance_m: float


@dataclass(frozen=True, slots=True)
class ProcessingContext:
    task_id: UUID
    video_id: UUID
    video_file_path: str
    telemetry_file_path: str | None
    has_gps: bool
    camera_height_m: float | None
    camera_tilt_deg: float | None
    camera_horizontal_fov_deg: float | None


@dataclass(frozen=True, slots=True)
class HazardCandidate:
    frame_id: UUID
    processing_task_id: UUID
    hazard_class_id: int
    confidence: float
    bounding_box: BoundingBox
    severity_score: float
    severity_level: SeverityLevel
    location: GeoPoint | None
