from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.hazard import HazardCandidate
from app.domain.enums import SeverityLevel, UserRole
from app.domain.value_objects import BoundingBox, GeoPoint
from app.infrastructure.database.models import HazardModel
from app.infrastructure.database.repositories import (
    AIPipelineRepository,
    VideoRepository,
)
from tests.api.test_auth_rbac import create_user


async def test_postgis_discards_same_class_within_distance_and_keeps_null_locations(
    db_session: AsyncSession,
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    video_repository = VideoRepository(db_session)
    _, task = await video_repository.create_upload_with_task(
        operator_id=operator.id,
        vehicle_id=None,
        video_file_path="videos/test.mp4",
        telemetry_file_path=None,
        original_filename="test.mp4",
        file_size_bytes=1024,
        has_gps=False,
    )
    pipeline = AIPipelineRepository(db_session)
    classes = await pipeline.get_hazard_classes()
    pothole = classes["pothole"]
    frame_one = await pipeline.create_frame(task.id, 0, 0.0)
    frame_two = await pipeline.create_frame(task.id, 1, 0.5)

    def candidate(frame_id, location):
        return HazardCandidate(
            frame_id=frame_id,
            processing_task_id=task.id,
            hazard_class_id=pothole.id,
            confidence=0.9,
            bounding_box=BoundingBox(10, 10, 20, 20),
            severity_score=0.1,
            severity_level=SeverityLevel.LOW,
            location=location,
        )

    first = await pipeline.save_hazard(
        candidate(frame_one, GeoPoint(41.3275, 19.8187)), 5.0
    )
    duplicate = await pipeline.save_hazard(
        candidate(frame_two, GeoPoint(41.3275001, 19.8187001)), 5.0
    )
    first_without_gps = await pipeline.save_hazard(candidate(frame_one, None), 5.0)
    second_without_gps = await pipeline.save_hazard(candidate(frame_two, None), 5.0)
    await pipeline.commit()

    assert first is not None
    assert duplicate is None
    assert first_without_gps is not None
    assert second_without_gps is not None
    count = await db_session.scalar(
        select(func.count())
        .select_from(HazardModel)
        .where(HazardModel.processing_task_id == task.id)
    )
    assert count == 3
