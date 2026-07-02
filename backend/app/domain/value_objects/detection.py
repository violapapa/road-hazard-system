from dataclasses import dataclass

from app.domain.enums import SeverityLevel


@dataclass(frozen=True, slots=True)
class BoundingBox:
    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True, slots=True)
class SeverityAssessment:
    score: float
    level: SeverityLevel


@dataclass(frozen=True, slots=True)
class GeoPoint:
    latitude: float
    longitude: float
