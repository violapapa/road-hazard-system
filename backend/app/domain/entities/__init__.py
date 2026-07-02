"""Pure domain entities."""

from app.domain.entities.media import ProcessingTask, Vehicle, VideoUpload
from app.domain.entities.notification import Notification
from app.domain.entities.user import NewUser, User

__all__ = [
    "HazardCandidate",
    "HazardClass",
    "NewUser",
    "Notification",
    "PipelineConfig",
    "ProcessingContext",
    "ProcessingTask",
    "User",
    "Vehicle",
    "VideoUpload",
]
from app.domain.entities.hazard import (
    HazardCandidate,
    HazardClass,
    PipelineConfig,
    ProcessingContext,
)
