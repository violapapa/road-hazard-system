from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import UserRole
from tests.api.test_auth_rbac import create_user, login


async def test_operator_creates_ticket_and_admin_advances_and_archives_it(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    admin = await create_user(db_session, UserRole.ADMIN)
    operator_token = await login(client, operator)
    admin_token = await login(client, admin)

    created = await client.post(
        "/api/v1/tickets",
        data={
            "subject": "Upload stalled",
            "description": "The processing status has not changed.",
        },
        files={"attachment": ("worker.log", b"diagnostic details", "text/plain")},
        headers={"Authorization": f"Bearer {operator_token}"},
    )
    assert created.status_code == 201, created.text
    assert created.json()["has_attachment"] is True
    assert created.json()["reporter_name"] == "Operator Test"
    assert created.json()["reporter_role"] == "OPERATOR"
    ticket_id = created.json()["id"]

    forbidden = await client.get(
        "/api/v1/tickets", headers={"Authorization": f"Bearer {operator_token}"}
    )
    listed = await client.get(
        "/api/v1/tickets", headers={"Authorization": f"Bearer {admin_token}"}
    )
    attachment = await client.get(
        f"/api/v1/tickets/{ticket_id}/attachment",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    reviewed = await client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "IN_REVIEW"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    resolved = await client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "RESOLVED"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    archived = await client.delete(
        f"/api/v1/tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert forbidden.status_code == 403
    assert listed.status_code == 200
    assert attachment.status_code == 200
    assert attachment.content == b"diagnostic details"
    assert any(item["id"] == ticket_id for item in listed.json()["items"])
    assert reviewed.json()["status"] == "IN_REVIEW"
    assert resolved.json()["status"] == "RESOLVED"
    assert archived.json()["is_archived"] is True


async def test_ticket_attachment_limit_and_status_transition_are_enforced(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    admin = await create_user(db_session, UserRole.ADMIN)
    operator_token = await login(client, operator)
    admin_token = await login(client, admin)
    oversized = await client.post(
        "/api/v1/tickets",
        data={
            "subject": "Large evidence",
            "description": "This attachment is intentionally too large.",
        },
        files={"attachment": ("trace.log", b"x" * (5 * 1024 * 1024 + 1), "text/plain")},
        headers={"Authorization": f"Bearer {operator_token}"},
    )
    created = await client.post(
        "/api/v1/tickets",
        data={
            "subject": "Transition check",
            "description": "Ticket transition should be sequential.",
        },
        headers={"Authorization": f"Bearer {operator_token}"},
    )
    invalid = await client.patch(
        f"/api/v1/tickets/{created.json()['id']}/status",
        json={"status": "RESOLVED"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    invalid_archive = await client.delete(
        f"/api/v1/tickets/{created.json()['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert oversized.status_code == 400
    assert created.status_code == 201
    assert invalid.status_code == 400
    assert invalid_archive.status_code == 400


async def test_planner_can_report_a_problem(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    planner = await create_user(db_session, UserRole.PLANNER)
    token = await login(client, planner)
    created = await client.post(
        "/api/v1/tickets",
        data={
            "subject": "Repeated AI classification",
            "description": "Several detections appear to use the wrong class.",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert created.status_code == 201, created.text
    assert created.json()["reporter_role"] == "PLANNER"
