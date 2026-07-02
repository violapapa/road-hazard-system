"""Operator vehicle registration and SD-01 upload endpoints."""

from functools import lru_cache
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto.media import (
    VehicleCreateRequest,
    VehicleResponse,
    VehicleUpdateRequest,
    VideoListResponse,
    VideoResponse,
    VideoUploadAcceptedResponse,
)
from app.application.services import FileValidator
from app.application.use_cases.media import VehicleService, VideoService
from app.core.config import Settings, get_settings
from app.domain.entities.user import User
from app.infrastructure.database.repositories import (
    VehicleRepository,
    VideoRepository,
)
from app.infrastructure.database.repositories.administration_repository import (
    AdministrationRepository,
)
from app.infrastructure.database.session import get_session
from app.infrastructure.messaging import CeleryVideoProcessingQueue
from app.infrastructure.storage import LocalFileStorage
from app.presentation.api.v1.dependencies import require_operator

router = APIRouter(tags=["Operator media"])


def get_vehicle_repository(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VehicleRepository:
    return VehicleRepository(session)


def get_video_repository(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VideoRepository:
    return VideoRepository(session)


@lru_cache
def get_video_processing_queue() -> CeleryVideoProcessingQueue:
    return CeleryVideoProcessingQueue()


def get_file_storage(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LocalFileStorage:
    validator = FileValidator(
        settings.max_video_upload_size_bytes,
        settings.max_telemetry_upload_size_bytes,
    )
    return LocalFileStorage(
        settings.storage_root,
        validator,
        settings.upload_chunk_size_bytes,
    )


def get_vehicle_service(
    repository: Annotated[VehicleRepository, Depends(get_vehicle_repository)],
) -> VehicleService:
    return VehicleService(repository)


def get_video_service(
    repository: Annotated[VideoRepository, Depends(get_video_repository)],
    vehicle_repository: Annotated[VehicleRepository, Depends(get_vehicle_repository)],
    storage: Annotated[LocalFileStorage, Depends(get_file_storage)],
    queue: Annotated[CeleryVideoProcessingQueue, Depends(get_video_processing_queue)],
) -> VideoService:
    return VideoService(repository, vehicle_repository, storage, queue)


@router.post(
    "/vehicles",
    response_model=VehicleResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_vehicle(
    request: VehicleCreateRequest,
    operator: Annotated[User, Depends(require_operator)],
    service: Annotated[VehicleService, Depends(get_vehicle_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VehicleResponse:
    vehicle = await service.create(operator_id=operator.id, **request.model_dump())
    await AdministrationRepository(session).audit(
        operator.id,
        "VEHICLE_CREATED",
        "vehicle",
        vehicle.id,
        {"plate_number": vehicle.plate_number},
    )
    await session.commit()
    return VehicleResponse.from_entity(vehicle)


@router.get("/vehicles/me", response_model=list[VehicleResponse])
async def list_vehicles(
    operator: Annotated[User, Depends(require_operator)],
    service: Annotated[VehicleService, Depends(get_vehicle_service)],
) -> list[VehicleResponse]:
    vehicles = await service.list_owned(operator.id)
    return [VehicleResponse.from_entity(vehicle) for vehicle in vehicles]


@router.put("/vehicles/{vehicle_id}", response_model=VehicleResponse)
async def update_vehicle(
    vehicle_id: UUID,
    request: VehicleUpdateRequest,
    operator: Annotated[User, Depends(require_operator)],
    service: Annotated[VehicleService, Depends(get_vehicle_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VehicleResponse:
    vehicle = await service.update_owned(
        operator.id, vehicle_id, request.model_dump(exclude_unset=True)
    )
    await AdministrationRepository(session).audit(
        operator.id,
        "VEHICLE_UPDATED",
        "vehicle",
        vehicle.id,
        {"fields": sorted(request.model_fields_set)},
    )
    await session.commit()
    return VehicleResponse.from_entity(vehicle)


@router.post(
    "/videos/upload",
    response_model=VideoUploadAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_video(
    operator: Annotated[User, Depends(require_operator)],
    service: Annotated[VideoService, Depends(get_video_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
    video: Annotated[UploadFile, File(description="MP4 video, at most 500 MiB")],
    telemetry: Annotated[
        UploadFile | None, File(description="Optional GPX file")
    ] = None,
    vehicle_id: Annotated[UUID | None, Form()] = None,
) -> VideoUploadAcceptedResponse:
    upload, task, warning = await service.upload(
        operator_id=operator.id,
        video_source=video,
        telemetry_source=telemetry,
        vehicle_id=vehicle_id,
    )
    await AdministrationRepository(session).audit(
        operator.id,
        "VIDEO_UPLOADED",
        "video_upload",
        upload.id,
        {"filename": upload.original_filename, "has_gps": upload.has_gps},
    )
    await session.commit()
    return VideoUploadAcceptedResponse(
        **VideoResponse.from_entity(upload).model_dump(),
        processing_task_id=task.id,
        status_url=f"/debug/status/{task.id}",
        warning=warning,
    )


@router.get("/videos/me", response_model=VideoListResponse)
async def list_my_videos(
    operator: Annotated[User, Depends(require_operator)],
    service: Annotated[VideoService, Depends(get_video_service)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> VideoListResponse:
    videos, total = await service.list_owned(operator.id, offset=offset, limit=limit)
    return VideoListResponse(
        items=[VideoResponse.from_entity(video) for video in videos],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.delete("/videos/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video(
    video_id: UUID,
    operator: Annotated[User, Depends(require_operator)],
    service: Annotated[VideoService, Depends(get_video_service)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    await service.soft_delete(operator.id, video_id)
    await AdministrationRepository(session).audit(
        operator.id, "VIDEO_SOFT_DELETED", "video_upload", video_id, {}
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
