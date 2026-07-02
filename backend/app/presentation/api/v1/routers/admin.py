"""Administrator-only user, configuration, and audit endpoints."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.administration import (
    AuditLogListResponse,
    AuditLogResponse,
    HazardClassConfig,
    SystemConfigResponse,
    SystemConfigUpdate,
)
from app.application.dto.users import (
    UpdateUserRoleRequest,
    UpdateUserStatusRequest,
    UserListResponse,
    UserResponse,
)
from app.application.use_cases.users import UserService
from app.domain.entities.user import User
from app.infrastructure.database.repositories.administration_repository import (
    AdministrationRepository,
)
from app.infrastructure.database.session import get_session
from app.presentation.api.v1.dependencies import require_admin
from app.presentation.api.v1.routers.users import get_user_service

router = APIRouter(prefix="/admin", tags=["Administration"])


def config_response(config, classes) -> SystemConfigResponse:
    return SystemConfigResponse(
        confidence_threshold=config.confidence_threshold,
        severity_low_max=config.severity_low_max,
        severity_medium_max=config.severity_medium_max,
        video_retention_days=config.video_retention_days,
        hazard_dedup_distance_m=config.hazard_dedup_distance_m,
        classes=[
            HazardClassConfig.model_validate(item, from_attributes=True)
            for item in classes
        ],
    )


@router.get("/users", response_model=UserListResponse)
async def list_users(
    admin: Annotated[User, Depends(require_admin)],
    service: Annotated[UserService, Depends(get_user_service)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> UserListResponse:
    del admin
    users, total = await service.list_users(offset=offset, limit=limit)
    return UserListResponse(
        items=[UserResponse.from_entity(user) for user in users],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.patch("/users/{user_id}/status", response_model=UserResponse)
async def update_user_status(
    user_id: UUID,
    request: UpdateUserStatusRequest,
    admin: Annotated[User, Depends(require_admin)],
    service: Annotated[UserService, Depends(get_user_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    user = await service.set_status(admin, user_id, request.status)
    await AdministrationRepository(session).audit(
        admin.id,
        "USER_STATUS_UPDATED",
        "user",
        user_id,
        {"status": request.status.value},
    )
    await session.commit()
    return UserResponse.from_entity(user)


@router.patch("/users/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: UUID,
    request: UpdateUserRoleRequest,
    admin: Annotated[User, Depends(require_admin)],
    service: Annotated[UserService, Depends(get_user_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    user = await service.change_role(admin, user_id, request.role)
    await AdministrationRepository(session).audit(
        admin.id, "USER_ROLE_UPDATED", "user", user_id, {"role": request.role.value}
    )
    await session.commit()
    return UserResponse.from_entity(user)


@router.get("/config", response_model=SystemConfigResponse)
async def get_config(
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SystemConfigResponse:
    return config_response(*await AdministrationRepository(session).config())


@router.put("/config", response_model=SystemConfigResponse)
async def update_config(
    payload: SystemConfigUpdate,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SystemConfigResponse:
    values = payload.model_dump(exclude={"class_weights"})
    return config_response(
        *await AdministrationRepository(session).update_config(
            admin_id=admin.id, values=values, weights=payload.class_weights
        )
    )


@router.get("/audit-logs", response_model=AuditLogListResponse)
async def audit_logs(
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
    user_id: UUID | None = None,
    action: str | None = None,
    date_from: Annotated[datetime | None, Query(alias="from")] = None,
    date_to: Annotated[datetime | None, Query(alias="to")] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> AuditLogListResponse:
    rows, total = await AdministrationRepository(session).list_audits(
        user_id=user_id,
        action=action,
        date_from=date_from,
        date_to=date_to,
        offset=offset,
        limit=limit,
    )
    return AuditLogListResponse(
        items=[
            AuditLogResponse.model_validate(item, from_attributes=True) for item in rows
        ],
        total=total,
    )
