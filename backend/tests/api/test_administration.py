from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import UserRole
from app.infrastructure.database.repositories import AIPipelineRepository
from tests.api.test_auth_rbac import create_user, login


async def test_admin_updates_runtime_config_and_action_is_audited(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    admin = await create_user(db_session, UserRole.ADMIN)
    token = await login(client, admin)
    headers = {"Authorization": f"Bearer {token}"}
    current = await client.get("/api/v1/admin/config", headers=headers)
    assert current.status_code == 200
    body = current.json()
    updated = await client.put(
        "/api/v1/admin/config",
        headers=headers,
        json={
            "confidence_threshold": 0.61,
            "severity_low_max": 0.31,
            "severity_medium_max": 0.62,
            "video_retention_days": 31,
            "hazard_dedup_distance_m": 4.5,
            "class_weights": {item["code"]: item["weight"] for item in body["classes"]},
        },
    )
    worker_config = await AIPipelineRepository(db_session).get_config()
    audits = await client.get(
        "/api/v1/admin/audit-logs?action=SYSTEM_CONFIG_UPDATED", headers=headers
    )

    assert updated.status_code == 200, updated.text
    assert float(updated.json()["confidence_threshold"]) == 0.61
    assert worker_config.confidence_threshold == 0.61
    assert audits.status_code == 200 and audits.json()["total"] == 1
    assert audits.json()["items"][0]["user_id"] == str(admin.id)


async def test_login_and_profile_changes_are_audited(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    admin = await create_user(db_session, UserRole.ADMIN)
    operator_token = await login(client, operator)
    admin_token = await login(client, admin)

    updated = await client.put(
        "/api/v1/users/me",
        json={"department": "Bridge Inspection"},
        headers={"Authorization": f"Bearer {operator_token}"},
    )
    audits = await client.get(
        f"/api/v1/admin/audit-logs?user_id={operator.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert updated.status_code == 200
    actions = {item["action"] for item in audits.json()["items"]}
    assert {"USER_LOGGED_IN", "PROFILE_UPDATED"} <= actions
