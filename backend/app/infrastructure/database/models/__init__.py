"""SQLAlchemy ORM models registered with the shared metadata."""

from app.infrastructure.database.models.ai import (
    HazardClassModel,
    HazardModel,
    SystemConfigModel,
    VideoFrameModel,
)
from app.infrastructure.database.models.administration import AuditLogModel
from app.infrastructure.database.models.notification import NotificationModel
from app.infrastructure.database.models.profile import (
    AdminProfileModel,
    OperatorProfileModel,
    PlannerProfileModel,
)
from app.infrastructure.database.models.preference import UserPreferenceModel
from app.infrastructure.database.models.ticket import SupportTicketModel
from app.infrastructure.database.models.user import UserModel
from app.infrastructure.database.models.video import (
    ProcessingTaskModel,
    VehicleModel,
    VideoUploadModel,
)
from app.infrastructure.database.models.zone import ZoneModel

__all__ = [
    "AdminProfileModel",
    "AuditLogModel",
    "HazardClassModel",
    "HazardModel",
    "NotificationModel",
    "OperatorProfileModel",
    "PlannerProfileModel",
    "ProcessingTaskModel",
    "SystemConfigModel",
    "SupportTicketModel",
    "UserPreferenceModel",
    "UserModel",
    "VehicleModel",
    "VideoFrameModel",
    "VideoUploadModel",
    "ZoneModel",
]
