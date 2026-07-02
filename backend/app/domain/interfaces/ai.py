"""AI model port consumed by the video-processing application."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from app.domain.value_objects import BoundingBox, GeoPoint


@dataclass(frozen=True, slots=True)
class ModelDetection:
    class_code: str
    confidence: float
    bounding_box: BoundingBox


@dataclass(slots=True)
class FrameData:
    frame_number: int
    timestamp_seconds: float
    image: object
    width: int
    height: int


class IAIModel(ABC):
    @abstractmethod
    def detect(self, image: object) -> list[ModelDetection]: ...


class IFrameExtractor(ABC):
    @abstractmethod
    def extract(self, video_path: Path) -> Iterator[FrameData]: ...


class ITelemetryReader(ABC):
    @abstractmethod
    def pair_at(self, seconds: float) -> tuple[GeoPoint, GeoPoint]: ...


class ITelemetryReaderFactory(ABC):
    @abstractmethod
    def open(self, path: Path) -> ITelemetryReader: ...
