"""Celery tasks for the asynchronous processing skeleton."""

import asyncio
import time
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.config import get_settings
from app.application.use_cases.ai_pipeline import ProcessVideoService
from app.domain.enums import VideoStatus
from sqlalchemy import select

from app.infrastructure.database.models import (
    AuditLogModel,
    ProcessingTaskModel,
    SystemConfigModel,
    VideoUploadModel,
)
from app.infrastructure.ai import (
    FrameExtractor,
    GPXTelemetryReaderFactory,
    YOLOv8Adapter,
)
from app.infrastructure.database.repositories import AIPipelineRepository
from app.infrastructure.database.session import async_session_factory, engine
from worker.celery_app import celery_app

_ai_model: YOLOv8Adapter | None = None


@celery_app.task(name="worker.tasks.ping_task")
def ping_task(value: int) -> int:
    """Simulate background work for three seconds, then double the input."""

    time.sleep(3)
    return value * 2


@celery_app.task(name="worker.tasks.process_video_mock_task")
def process_video_mock_task(task_id: str) -> str:
    """Temporarily complete a video without AI; replaced during Phases G-H."""

    return asyncio.run(_process_video_mock(UUID(task_id)))


async def _process_video_mock(task_id: UUID) -> str:
    settings = get_settings()
    try:
        if settings.simulate_ai_failure:
            raise RuntimeError(
                "Artificial processing failure requested by configuration."
            )
        async with async_session_factory() as session:
            task = await session.get(ProcessingTaskModel, task_id)
            if task is None or not task.is_active:
                return "IGNORED"
            task.started_at = datetime.now(UTC)
            await session.commit()

        await asyncio.sleep(settings.mock_processing_delay_seconds)

        async with async_session_factory() as session:
            task = await session.get(ProcessingTaskModel, task_id)
            if task is None or not task.is_active:
                return "IGNORED"
            repository = AIPipelineRepository(session)
            await repository.complete(task_id)
            await repository.commit()
        return VideoStatus.COMPLETED.value
    except Exception as exc:
        retry_id = await _handle_failure(task_id, exc)
        if retry_id:
            process_video_mock_task.apply_async(
                args=(str(retry_id),),
                task_id=str(retry_id),
                countdown=settings.processing_retry_delay_seconds,
            )
        raise
    finally:
        await engine.dispose()


def _get_ai_model() -> YOLOv8Adapter:
    global _ai_model
    if _ai_model is None:
        _ai_model = YOLOv8Adapter(get_settings().ai_model_weights_path)
    return _ai_model


@celery_app.task(name="worker.tasks.process_video_task")
def process_video_task(task_id: str) -> dict[str, int]:
    """Run extraction, inference, severity, geolocation, and persistence."""

    return asyncio.run(_process_video(UUID(task_id)))


async def _process_video(task_id: UUID) -> dict[str, int]:
    try:
        if get_settings().simulate_ai_failure:
            raise RuntimeError(
                "Artificial processing failure requested by configuration."
            )
        async with async_session_factory() as session:
            repository = AIPipelineRepository(session)
            service = ProcessVideoService(
                repository,
                FrameExtractor(get_settings().frame_sample_fps),
                _get_ai_model(),
                get_settings().storage_root,
                GPXTelemetryReaderFactory(),
            )
            result = await service.process(task_id)
            return {
                "frames": result.frames,
                "detections": result.detections,
                "hazards_saved": result.hazards_saved,
                "duplicates_discarded": result.duplicates_discarded,
            }
    except Exception as exc:
        retry_id = await _handle_failure(task_id, exc)
        if retry_id:
            process_video_task.apply_async(
                args=(str(retry_id),),
                task_id=str(retry_id),
                countdown=get_settings().processing_retry_delay_seconds,
            )
        raise
    finally:
        await engine.dispose()


async def _handle_failure(task_id: UUID, exc: Exception) -> UUID | None:
    async with async_session_factory() as session:
        repository = AIPipelineRepository(session)
        retry_id = await repository.schedule_retry(
            task_id, str(exc), get_settings().max_processing_attempts
        )
        if retry_id is None:
            await repository.notify_final_failure(task_id)
        session.add(
            AuditLogModel(
                user_id=None,
                action=(
                    "WORKER_PROCESSING_FAILED"
                    if retry_id is None
                    else "WORKER_RETRY_SCHEDULED"
                ),
                entity_type="processing_task",
                entity_id=task_id,
                details={
                    "error_type": type(exc).__name__,
                    "message": str(exc)[:2000],
                    "retry_task_id": str(retry_id) if retry_id else None,
                },
            )
        )
        await repository.commit()
        return retry_id


@celery_app.task(name="worker.tasks.apply_video_retention_task")
def apply_video_retention_task() -> int:
    return asyncio.run(_apply_video_retention())


async def _apply_video_retention() -> int:
    settings = get_settings()
    root = settings.storage_root.resolve()
    deleted = 0
    try:
        async with async_session_factory() as session:
            config = await session.get(SystemConfigModel, 1)
            if config is None:
                raise RuntimeError("System configuration is missing.")
            cutoff = datetime.now(UTC) - timedelta(days=config.video_retention_days)
            uploads = (
                await session.scalars(
                    select(VideoUploadModel).where(
                        VideoUploadModel.uploaded_at < cutoff,
                        VideoUploadModel.is_deleted.is_(False),
                    )
                )
            ).all()
            for upload in uploads:
                path = (root / upload.video_file_path).resolve()
                if root in path.parents:
                    await asyncio.to_thread(path.unlink, missing_ok=True)
                upload.is_deleted = True
                upload.deleted_at = datetime.now(UTC)
                deleted += 1
            session.add(
                AuditLogModel(
                    user_id=None,
                    action="VIDEO_RETENTION_APPLIED",
                    entity_type="video_upload",
                    entity_id=None,
                    details={
                        "deleted": deleted,
                        "retention_days": config.video_retention_days,
                    },
                )
            )
            await session.commit()
        return deleted
    finally:
        await engine.dispose()
