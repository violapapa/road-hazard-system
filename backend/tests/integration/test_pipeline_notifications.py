from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.hazard import HazardCandidate
from app.domain.enums import SeverityLevel, UserRole
from app.domain.value_objects import BoundingBox
from app.infrastructure.database.models import NotificationModel
from app.infrastructure.database.repositories import (
    AIPipelineRepository,
    VideoRepository,
)
from tests.api.test_auth_rbac import create_user


async def test_completion_notifies_operator_and_high_severity_notifies_planner(
    db_session: AsyncSession,
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    planner = await create_user(db_session, UserRole.PLANNER)
    _, task = await VideoRepository(db_session).create_upload_with_task(
        operator_id=operator.id,
        vehicle_id=None,
        video_file_path="videos/high.mp4",
        telemetry_file_path=None,
        original_filename="high.mp4",
        file_size_bytes=100,
        has_gps=False,
    )
    repository = AIPipelineRepository(db_session)
    frame_id = await repository.create_frame(task.id, 0, 0.0)
    hazard_class = (await repository.get_hazard_classes())["flood"]
    await repository.save_hazard(
        HazardCandidate(
            frame_id,
            task.id,
            hazard_class.id,
            0.95,
            BoundingBox(0, 0, 100, 100),
            0.9,
            SeverityLevel.HIGH,
            None,
        ),
        5.0,
    )
    await repository.complete(task.id)
    await repository.commit()

    notifications = (
        await db_session.scalars(
            select(NotificationModel).where(
                NotificationModel.user_id.in_([operator.id, planner.id])
            )
        )
    ).all()
    assert {(item.user_id, item.type) for item in notifications} == {
        (operator.id, "PROCESSING_COMPLETED"),
        (planner.id, "HIGH_SEVERITY"),
    }
