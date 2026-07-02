import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import UserRole
from tests.api.test_auth_rbac import create_user, login


@pytest.mark.parametrize(
    ("role", "method", "path"),
    [
        (UserRole.OPERATOR, "GET", "/api/v1/admin/config"),
        (UserRole.OPERATOR, "GET", "/api/v1/hazards"),
        (UserRole.OPERATOR, "GET", "/api/v1/reports/export?format=csv"),
        (UserRole.PLANNER, "GET", "/api/v1/admin/users"),
        (UserRole.PLANNER, "GET", "/api/v1/vehicles/me"),
        (UserRole.PLANNER, "GET", "/api/v1/videos/me"),
        (UserRole.ADMIN, "GET", "/api/v1/vehicles/me"),
        (UserRole.ADMIN, "GET", "/api/v1/videos/me"),
        (UserRole.ADMIN, "POST", "/api/v1/tickets"),
    ],
)
async def test_negative_role_endpoint_combinations_return_403(
    client: AsyncClient,
    db_session: AsyncSession,
    role: UserRole,
    method: str,
    path: str,
) -> None:
    user = await create_user(db_session, role)
    token = await login(client, user)
    response = await client.request(
        method, path, headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/users/me",
        "/api/v1/vehicles/me",
        "/api/v1/hazards",
        "/api/v1/admin/users",
        "/api/v1/notifications/me",
    ],
)
async def test_protected_endpoints_reject_anonymous_requests(
    client: AsyncClient, path: str
) -> None:
    assert (await client.get(path)).status_code == 401
