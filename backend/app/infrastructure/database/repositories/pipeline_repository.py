from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from geoalchemy2.elements import WKTElement
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.hazard import (
    HazardCandidate,
    HazardClass,
    PipelineConfig,
    ProcessingContext,
)
from app.domain.enums import VideoStatus
from app.domain.enums import SeverityLevel, UserRole
from app.domain.interfaces.pipeline import IAIPipelineRepository
from app.infrastructure.database.models import (
    HazardClassModel,
    HazardModel,
    ProcessingTaskModel,
    SystemConfigModel,
    NotificationModel,
    UserModel,
    UserPreferenceModel,
    VehicleModel,
    VideoFrameModel,
    VideoUploadModel,
)


class AIPipelineRepository(IAIPipelineRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_context(self, task_id: UUID) -> ProcessingContext | None:
        row = (
            await self.session.execute(
                select(ProcessingTaskModel, VideoUploadModel, VehicleModel)
                .join(
                    VideoUploadModel,
                    VideoUploadModel.id == ProcessingTaskModel.video_upload_id,
                )
                .outerjoin(VehicleModel, VehicleModel.id == VideoUploadModel.vehicle_id)
                .where(ProcessingTaskModel.id == task_id)
            )
        ).one_or_none()
        if row is None:
            return None
        task, upload, vehicle = row
        return ProcessingContext(
            task.id,
            upload.id,
            upload.video_file_path,
            upload.telemetry_file_path,
            upload.has_gps,
            float(vehicle.camera_mount_height_m) if vehicle else None,
            float(vehicle.camera_tilt_angle_deg) if vehicle else None,
            float(vehicle.camera_horizontal_fov_deg) if vehicle else None,
        )

    async def get_config(self) -> PipelineConfig:
        model = await self.session.get(SystemConfigModel, 1)
        if model is None:
            raise RuntimeError("The singleton system configuration is missing.")
        return PipelineConfig(
            float(model.confidence_threshold),
            float(model.severity_low_max),
            float(model.severity_medium_max),
            float(model.hazard_dedup_distance_m),
        )

    async def get_hazard_classes(self) -> dict[str, HazardClass]:
        models = (
            await self.session.scalars(
                select(HazardClassModel).where(HazardClassModel.is_active.is_(True))
            )
        ).all()
        return {
            model.code: HazardClass(model.id, model.code, float(model.weight))
            for model in models
        }

    async def set_status(self, task_id: UUID, status: VideoStatus) -> None:
        task = await self._task(task_id)
        upload = await self.session.get(VideoUploadModel, task.video_upload_id)
        task.status = status
        task.started_at = task.started_at or datetime.now(UTC)
        if upload:
            upload.current_status = status
        await self.session.flush()

    async def create_frame(
        self, task_id: UUID, frame_number: int, timestamp_seconds: float
    ) -> UUID:
        model = VideoFrameModel(
            processing_task_id=task_id,
            frame_number=frame_number,
            frame_timestamp_seconds=Decimal(str(round(timestamp_seconds, 3))),
        )
        self.session.add(model)
        await self.session.flush()
        return model.id

    async def save_hazard(
        self, candidate: HazardCandidate, dedup_distance_m: float
    ) -> UUID | None:
        location = None
        if candidate.location:
            location = WKTElement(
                f"POINT({candidate.location.longitude} {candidate.location.latitude})",
                srid=4326,
            )
            duplicate = await self.session.scalar(
                select(HazardModel.id)
                .where(
                    HazardModel.hazard_class_id == candidate.hazard_class_id,
                    HazardModel.location_point.is_not(None),
                    func.ST_DWithin(
                        HazardModel.location_point, location, dedup_distance_m
                    ),
                )
                .limit(1)
            )
            if duplicate is not None:
                return None
        box = candidate.bounding_box
        model = HazardModel(
            frame_id=candidate.frame_id,
            processing_task_id=candidate.processing_task_id,
            hazard_class_id=candidate.hazard_class_id,
            confidence_score=Decimal(str(round(candidate.confidence, 3))),
            bbox_x=Decimal(str(round(box.x, 3))),
            bbox_y=Decimal(str(round(box.y, 3))),
            bbox_width=Decimal(str(round(box.width, 3))),
            bbox_height=Decimal(str(round(box.height, 3))),
            severity_score=Decimal(str(round(candidate.severity_score, 3))),
            severity_level=candidate.severity_level,
            location_point=location,
        )
        self.session.add(model)
        await self.session.flush()
        if candidate.severity_level is SeverityLevel.HIGH:
            planner_ids = (
                await self.session.scalars(
                    select(UserModel.id)
                    .join(
                        UserPreferenceModel, UserPreferenceModel.user_id == UserModel.id
                    )
                    .where(
                        UserModel.role == UserRole.PLANNER,
                        UserModel.is_active.is_(True),
                        UserPreferenceModel.notifications_enabled.is_(True),
                    )
                )
            ).all()
            self.session.add_all(
                [
                    NotificationModel(
                        user_id=user_id,
                        type="HIGH_SEVERITY",
                        message="A new high-severity road hazard requires attention.",
                        related_entity_type="hazard",
                        related_entity_id=model.id,
                    )
                    for user_id in planner_ids
                ]
            )
        return model.id

    async def complete(self, task_id: UUID) -> None:
        task = await self._task(task_id)
        upload = await self.session.get(VideoUploadModel, task.video_upload_id)
        task.status, task.is_active, task.completed_at, task.error_message = (
            VideoStatus.COMPLETED,
            False,
            datetime.now(UTC),
            None,
        )
        if upload:
            upload.current_status = VideoStatus.COMPLETED
            self.session.add(
                NotificationModel(
                    user_id=upload.operator_id,
                    type="PROCESSING_COMPLETED",
                    message=f"Video {upload.original_filename} finished processing.",
                    related_entity_type="video_upload",
                    related_entity_id=upload.id,
                )
            )
        await self.session.flush()

    async def fail(self, task_id: UUID, message: str) -> None:
        task = await self.session.get(ProcessingTaskModel, task_id)
        if not task:
            return
        upload = await self.session.get(VideoUploadModel, task.video_upload_id)
        task.status, task.is_active, task.completed_at, task.error_message = (
            VideoStatus.FAILED,
            False,
            datetime.now(UTC),
            message[:4000],
        )
        if upload:
            upload.current_status = VideoStatus.FAILED
        await self.session.flush()

    async def schedule_retry(
        self, task_id: UUID, message: str, max_attempts: int
    ) -> UUID | None:
        task = await self._task(task_id)
        await self.fail(task_id, message)
        if task.attempt_number >= max_attempts:
            return None
        await self.session.flush()
        retry = ProcessingTaskModel(
            video_upload_id=task.video_upload_id,
            attempt_number=task.attempt_number + 1,
            is_active=True,
            status=VideoStatus.PENDING,
        )
        self.session.add(retry)
        upload = await self.session.get(VideoUploadModel, task.video_upload_id)
        if upload:
            upload.current_status = VideoStatus.PENDING
        await self.session.flush()
        return retry.id

    async def notify_final_failure(self, task_id: UUID) -> None:
        task = await self._task(task_id)
        upload = await self.session.get(VideoUploadModel, task.video_upload_id)
        if upload:
            self.session.add(
                NotificationModel(
                    user_id=upload.operator_id,
                    type="PROCESSING_FAILED",
                    message=f"Video {upload.original_filename} failed after all retry attempts.",
                    related_entity_type="video_upload",
                    related_entity_id=upload.id,
                )
            )

    async def commit(self) -> None:
        await self.session.commit()

    async def _task(self, task_id: UUID) -> ProcessingTaskModel:
        task = await self.session.get(ProcessingTaskModel, task_id)
        if task is None:
            raise LookupError(f"Processing task not found: {task_id}")
        return task
