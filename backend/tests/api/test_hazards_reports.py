from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.domain.entities.hazard import HazardCandidate
from app.domain.enums import SeverityLevel, UserRole
from app.domain.value_objects import BoundingBox, GeoPoint
from app.infrastructure.database.repositories import (
    AIPipelineRepository,
    VideoRepository,
)
from app.infrastructure.database.models import HazardModel
from tests.api.test_auth_rbac import create_user, login


async def seed_hazard(session: AsyncSession):
    operator = await create_user(session, UserRole.OPERATOR)
    _, task = await VideoRepository(session).create_upload_with_task(
        operator_id=operator.id,
        vehicle_id=None,
        video_file_path="videos/map.mp4",
        telemetry_file_path="telemetry/map.gpx",
        original_filename="map.mp4",
        file_size_bytes=1024,
        has_gps=True,
    )
    pipeline = AIPipelineRepository(session)
    hazard_class = (await pipeline.get_hazard_classes())["pothole"]
    frame = await pipeline.create_frame(task.id, 4, 2.0)
    hazard_id = await pipeline.save_hazard(
        HazardCandidate(
            frame_id=frame,
            processing_task_id=task.id,
            hazard_class_id=hazard_class.id,
            confidence=0.95,
            bounding_box=BoundingBox(10, 20, 30, 40),
            severity_score=0.91,
            severity_level=SeverityLevel.HIGH,
            location=GeoPoint(41.3275, 19.8187),
        ),
        5.0,
    )
    await pipeline.commit()
    assert hazard_id is not None
    return hazard_id


async def test_planner_resolves_hazard_and_removes_it_from_active_results(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    hazard_id = await seed_hazard(db_session)
    planner = await create_user(db_session, UserRole.PLANNER)
    operator = await create_user(db_session, UserRole.OPERATOR)
    planner_headers = {"Authorization": f"Bearer {await login(client, planner)}"}
    operator_headers = {"Authorization": f"Bearer {await login(client, operator)}"}

    forbidden = await client.delete(
        f"/api/v1/hazards/{hazard_id}", headers=operator_headers
    )
    resolved = await client.delete(
        f"/api/v1/hazards/{hazard_id}", headers=planner_headers
    )
    listed = await client.get("/api/v1/hazards", headers=planner_headers)
    repeated = await client.delete(
        f"/api/v1/hazards/{hazard_id}", headers=planner_headers
    )
    db_session.expire_all()
    model = await db_session.scalar(
        select(HazardModel).where(HazardModel.id == hazard_id)
    )

    assert forbidden.status_code == 403
    assert resolved.status_code == 204
    assert listed.status_code == 200
    assert all(item["id"] != str(hazard_id) for item in listed.json()["items"])
    assert repeated.status_code == 404
    assert model is not None
    assert model.resolved_at is not None
    assert model.resolved_by_user_id == planner.id


async def test_planner_hazard_zone_and_exports_share_filters(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_hazard(db_session)
    planner = await create_user(db_session, UserRole.PLANNER)
    admin = await create_user(db_session, UserRole.ADMIN)
    token = await login(client, planner)
    headers = {"Authorization": f"Bearer {token}"}
    admin_headers = {"Authorization": f"Bearer {await login(client, admin)}"}
    zone = await client.post(
        "/api/v1/zones",
        headers=admin_headers,
        json={
            "name": "Central Tirana",
            "type": "Polygon",
            "coordinates": [
                [
                    [19.80, 41.31],
                    [19.84, 41.31],
                    [19.84, 41.34],
                    [19.80, 41.34],
                    [19.80, 41.31],
                ]
            ],
        },
    )
    assert zone.status_code == 201, zone.text
    params = {"class": "pothole", "level": "HIGH", "zone_id": zone.json()["id"]}
    listed = await client.get("/api/v1/hazards", params=params, headers=headers)
    csv_report = await client.get(
        "/api/v1/reports/export", params={"format": "csv", **params}, headers=headers
    )
    pdf_report = await client.get(
        "/api/v1/reports/export", params={"format": "pdf", **params}, headers=headers
    )

    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["frame_timestamp_seconds"] == 2.0
    assert listed.json()["items"][0]["zone_name"] == "Central Tirana"
    assert csv_report.status_code == 200 and csv_report.text.count("pothole") == 1
    assert pdf_report.status_code == 200 and pdf_report.content.startswith(b"%PDF")


async def test_operator_cannot_access_planner_hazards(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    token = await login(client, operator)
    response = await client.get(
        "/api/v1/hazards", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403


async def test_only_admin_can_create_rename_and_delete_zones(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    admin = await create_user(db_session, UserRole.ADMIN)
    planner = await create_user(db_session, UserRole.PLANNER)
    admin_headers = {"Authorization": f"Bearer {await login(client, admin)}"}
    planner_headers = {"Authorization": f"Bearer {await login(client, planner)}"}
    created = await client.post(
        "/api/v1/zones",
        headers=admin_headers,
        json={
            "name": "Temporary zone",
            "type": "Polygon",
            "coordinates": [
                [
                    [19.80, 41.31],
                    [19.81, 41.31],
                    [19.81, 41.32],
                    [19.80, 41.32],
                    [19.80, 41.31],
                ]
            ],
        },
    )
    zone_id = created.json()["id"]

    forbidden_create = await client.post(
        "/api/v1/zones",
        json={
            "name": "Planner zone",
            "type": "Polygon",
            "coordinates": [[[19.8, 41.3], [19.9, 41.3], [19.9, 41.4], [19.8, 41.3]]],
        },
        headers=planner_headers,
    )
    forbidden_rename = await client.patch(
        f"/api/v1/zones/{zone_id}",
        json={"name": "Unauthorized name"},
        headers=planner_headers,
    )
    renamed = await client.patch(
        f"/api/v1/zones/{zone_id}",
        json={"name": "Corrected zone"},
        headers=admin_headers,
    )
    forbidden = await client.delete(f"/api/v1/zones/{zone_id}", headers=planner_headers)
    deleted = await client.delete(f"/api/v1/zones/{zone_id}", headers=admin_headers)
    missing = await client.delete(f"/api/v1/zones/{zone_id}", headers=admin_headers)

    assert created.status_code == 201
    assert forbidden_create.status_code == 403
    assert forbidden_rename.status_code == 403
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Corrected zone"
    assert forbidden.status_code == 403
    assert deleted.status_code == 204
    assert missing.status_code == 404
