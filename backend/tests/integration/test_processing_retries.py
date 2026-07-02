from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import UserRole, VideoStatus
from app.infrastructure.database.models import NotificationModel, ProcessingTaskModel
from app.infrastructure.database.repositories import (
    AIPipelineRepository,
    VideoRepository,
)
from tests.api.test_auth_rbac import create_user


async def test_retry_attempts_are_persisted_and_final_failure_notifies_operator(
    db_session: AsyncSession,
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    _, first = await VideoRepository(db_session).create_upload_with_task(
        operator_id=operator.id,
        vehicle_id=None,
        video_file_path="videos/failure.mp4",
        telemetry_file_path=None,
        original_filename="failure.mp4",
        file_size_bytes=100,
        has_gps=False,
    )
    repository = AIPipelineRepository(db_session)

    second_id = await repository.schedule_retry(first.id, "failure one", 3)
    assert second_id is not None
    third_id = await repository.schedule_retry(second_id, "failure two", 3)
    assert third_id is not None
    exhausted = await repository.schedule_retry(third_id, "failure three", 3)
    assert exhausted is None
    await repository.notify_final_failure(third_id)
    await repository.commit()

    attempts = (
        await db_session.scalars(
            select(ProcessingTaskModel)
            .where(ProcessingTaskModel.video_upload_id == first.video_upload_id)
            .order_by(ProcessingTaskModel.attempt_number)
        )
    ).all()
    assert [item.attempt_number for item in attempts] == [1, 2, 3]
    assert all(item.status is VideoStatus.FAILED for item in attempts)
    assert not any(item.is_active for item in attempts)
    notification = await db_session.scalar(
        select(NotificationModel).where(NotificationModel.user_id == operator.id)
    )
    assert notification is not None
    assert notification.type == "PROCESSING_FAILED"
