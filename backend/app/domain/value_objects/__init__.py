"""Pure domain value objects."""

from app.domain.value_objects.auth import TokenClaims, TokenPair
from app.domain.value_objects.detection import BoundingBox, GeoPoint, SeverityAssessment
from app.domain.value_objects.task import TaskStatus
from app.domain.value_objects.storage import StoredFile

__all__ = [
    "BoundingBox",
    "GeoPoint",
    "SeverityAssessment",
    "StoredFile",
    "TaskStatus",
    "TokenClaims",
    "TokenPair",
]
