"""Concrete frame extraction and model-serving adapters."""

from app.infrastructure.ai.frame_extractor import FrameExtractor
from app.infrastructure.ai.telemetry import (
    GPXTelemetryReader,
    GPXTelemetryReaderFactory,
)
from app.infrastructure.ai.yolo_adapter import YOLOv8Adapter

__all__ = [
    "FrameExtractor",
    "GPXTelemetryReader",
    "GPXTelemetryReaderFactory",
    "YOLOv8Adapter",
]
