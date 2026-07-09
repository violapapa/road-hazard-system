from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.hazards import (
    HazardListResponse,
    HazardResponse,
    ZoneCreate,
    ZoneResponse,
    ZoneUpdate,
)
from app.domain.entities.user import User
from app.domain.enums import SeverityLevel, UserRole
from app.core.config import Settings, get_settings
from app.infrastructure.database.models import VideoUploadModel
from app.infrastructure.database.repositories.hazard_query_repository import (
    HazardQueryRepository,
)
from app.infrastructure.database.repositories.administration_repository import (
    AdministrationRepository,
)
from app.infrastructure.database.session import get_session
from app.presentation.api.v1.dependencies import require_admin, require_role

router = APIRouter(tags=["Planner hazards"])
require_planner_or_admin = require_role({UserRole.PLANNER, UserRole.ADMIN})


def repository(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> HazardQueryRepository:
    return HazardQueryRepository(session)


def hazard_list(rows: list[dict]) -> HazardListResponse:
    items = [HazardResponse(**row) for row in rows]
    return HazardListResponse(items=items, total=len(items))


@router.delete("/hazards/{hazard_id}", status_code=status.HTTP_204_NO_CONTENT)
async def resolve_hazard(
    hazard_id: UUID,
    current_user: Annotated[User, Depends(require_planner_or_admin)],
    repo: Annotated[HazardQueryRepository, Depends(repository)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    if not await repo.resolve_hazard(hazard_id, current_user.id):
        raise HTTPException(status_code=404, detail="Active hazard not found.")
    await AdministrationRepository(session).audit(
        current_user.id,
        "HAZARD_RESOLVED",
        "hazard",
        hazard_id,
        {},
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/hazards", response_model=HazardListResponse)
async def list_hazards(
    _user: Annotated[User, Depends(require_planner_or_admin)],
    repo: Annotated[HazardQueryRepository, Depends(repository)],
    class_code: Annotated[str | None, Query(alias="class")] = None,
    level: SeverityLevel | None = None,
    date_from: Annotated[datetime | None, Query(alias="from")] = None,
    date_to: Annotated[datetime | None, Query(alias="to")] = None,
    zone_id: UUID | None = None,
) -> HazardListResponse:
    return hazard_list(
        await repo.list_hazards(
            class_code=class_code,
            level=level,
            date_from=date_from,
            date_to=date_to,
            zone_id=zone_id,
        )
    )


@router.get("/videos/{video_id}/hazards", response_model=HazardListResponse)
async def video_hazards(
    video_id: UUID,
    _user: Annotated[User, Depends(require_planner_or_admin)],
    repo: Annotated[HazardQueryRepository, Depends(repository)],
) -> HazardListResponse:
    return hazard_list(await repo.list_video_hazards(video_id))


@router.get("/videos/{video_id}/content", response_class=FileResponse)
async def video_content(
    video_id: UUID,
    _user: Annotated[User, Depends(require_planner_or_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FileResponse:
    upload = await session.get(VideoUploadModel, video_id)
    if upload is None or upload.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Video not found."
        )
    root = settings.storage_root.resolve()
    path = (root / upload.video_file_path).resolve()
    if root not in path.parents or not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Video file not found."
        )
    return FileResponse(
        path,
        media_type="video/mp4",
        filename=upload.original_filename,
        content_disposition_type="inline",
    )


@router.post("/zones", response_model=ZoneResponse, status_code=201)
async def create_zone(
    payload: ZoneCreate,
    current_user: Annotated[User, Depends(require_admin)],
    repo: Annotated[HazardQueryRepository, Depends(repository)],
) -> ZoneResponse:
    return ZoneResponse(
        **await repo.create_zone(current_user.id, payload.name, payload.coordinates)
    )


@router.get("/zones", response_model=list[ZoneResponse])
async def list_zones(
    _user: Annotated[User, Depends(require_planner_or_admin)],
    repo: Annotated[HazardQueryRepository, Depends(repository)],
) -> list[ZoneResponse]:
    return [ZoneResponse(**item) for item in await repo.list_zones()]


@router.patch("/zones/{zone_id}", response_model=ZoneResponse)
async def rename_zone(
    zone_id: UUID,
    payload: ZoneUpdate,
    current_user: Annotated[User, Depends(require_admin)],
    repo: Annotated[HazardQueryRepository, Depends(repository)],
) -> ZoneResponse:
    result, zone = await repo.rename_zone(
        zone_id,
        current_user.id,
        payload.name,
        allow_any=True,
    )
    if result == "not_found":
        raise HTTPException(status_code=404, detail="Zone not found.")
    return ZoneResponse(**zone)


@router.delete("/zones/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_zone(
    zone_id: UUID,
    current_user: Annotated[User, Depends(require_admin)],
    repo: Annotated[HazardQueryRepository, Depends(repository)],
) -> Response:
    result = await repo.delete_zone(
        zone_id,
        current_user.id,
        allow_any=True,
    )
    if result == "not_found":
        raise HTTPException(status_code=404, detail="Zone not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
