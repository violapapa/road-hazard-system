from uuid import uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import UserRole
from app.infrastructure.database.models import NotificationModel
from tests.api.test_auth_rbac import create_user, login


async def test_user_lists_and_marks_only_owned_notifications(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    other = await create_user(db_session, UserRole.OPERATOR)
    notification = NotificationModel(
        user_id=operator.id,
        type="PROCESSING_COMPLETED",
        message="Processing complete.",
        related_entity_type="video_upload",
        related_entity_id=uuid4(),
    )
    db_session.add(notification)
    await db_session.commit()
    operator_token = await login(client, operator)
    other_token = await login(client, other)

    listed = await client.get(
        "/api/v1/notifications/me?unread_only=true",
        headers={"Authorization": f"Bearer {operator_token}"},
    )
    forbidden = await client.patch(
        f"/api/v1/notifications/{notification.id}/read",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    marked = await client.patch(
        f"/api/v1/notifications/{notification.id}/read",
        headers={"Authorization": f"Bearer {operator_token}"},
    )

    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert forbidden.status_code == 404
    assert marked.status_code == 200
    assert marked.json()["is_read"] is True
