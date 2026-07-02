"""Data-transfer objects exposed by the application layer."""

from app.application.dto.health import HealthResponse
from app.application.dto.media import (
    VehicleCreateRequest,
    VehicleResponse,
    VehicleUpdateRequest,
    VideoListResponse,
    VideoResponse,
    VideoUploadAcceptedResponse,
)
from app.application.dto.notifications import (
    NotificationListResponse,
    NotificationResponse,
)
from app.application.dto.preferences import PreferenceResponse, PreferenceUpdateRequest
from app.application.dto.auth import (
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenPairResponse,
)
from app.application.dto.tasks import TaskAcceptedResponse, TaskStatusResponse
from app.application.dto.users import (
    ChangePasswordRequest,
    UpdateProfileRequest,
    UpdateUserRoleRequest,
    UpdateUserStatusRequest,
    UserListResponse,
    UserResponse,
)

__all__ = [
    "ChangePasswordRequest",
    "HealthResponse",
    "LoginRequest",
    "NotificationListResponse",
    "NotificationResponse",
    "PreferenceResponse",
    "PreferenceUpdateRequest",
    "RefreshTokenRequest",
    "RegisterRequest",
    "TaskAcceptedResponse",
    "TaskStatusResponse",
    "TokenPairResponse",
    "UpdateProfileRequest",
    "UpdateUserRoleRequest",
    "UpdateUserStatusRequest",
    "VehicleCreateRequest",
    "VehicleResponse",
    "VehicleUpdateRequest",
    "VideoListResponse",
    "VideoResponse",
    "VideoUploadAcceptedResponse",
    "UserListResponse",
    "UserResponse",
]
