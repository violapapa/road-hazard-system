"""Ports implemented by infrastructure adapters."""

from app.domain.interfaces.ai import (
    FrameData,
    IAIModel,
    IFrameExtractor,
    ITelemetryReader,
    ITelemetryReaderFactory,
    ModelDetection,
)
from app.domain.interfaces.media import (
    IFileStorage,
    IUploadStream,
    IVehicleRepository,
    IVideoProcessingQueue,
    IVideoRepository,
)
from app.domain.interfaces.notification import INotificationRepository
from app.domain.interfaces.pipeline import IAIPipelineRepository
from app.domain.interfaces.security import IPasswordHasher, ITokenHandler
from app.domain.interfaces.task_queue import ITaskQueue
from app.domain.interfaces.user_repository import IUserRepository

__all__ = [
    "IFileStorage",
    "FrameData",
    "IAIModel",
    "IAIPipelineRepository",
    "IFrameExtractor",
    "ITelemetryReader",
    "ITelemetryReaderFactory",
    "IPasswordHasher",
    "INotificationRepository",
    "ITaskQueue",
    "ITokenHandler",
    "IUploadStream",
    "IUserRepository",
    "IVehicleRepository",
    "IVideoProcessingQueue",
    "IVideoRepository",
    "ModelDetection",
]
