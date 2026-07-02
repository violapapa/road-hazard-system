from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import NewUser, User
from app.domain.enums import UserRole
from app.infrastructure.database.repositories import UserRepository
from app.infrastructure.security import PasswordHasher

TEST_PASSWORD = "RoadSafety!2026"


async def create_user(session: AsyncSession, role: UserRole) -> User:
    repository = UserRepository(session)
    suffix = uuid4().hex
    user = await repository.create(
        NewUser(
            name=role.value.title(),
            surname="Test",
            email=f"{role.value.lower()}.{suffix}@example.test",
            password_hash=PasswordHasher().hash(TEST_PASSWORD),
            role=role,
            department="Road Operations" if role is UserRole.OPERATOR else None,
        )
    )
    await repository.commit()
    return user


async def login(client: AsyncClient, user: User) -> str:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["refresh_token"]
    return body["access_token"]


@pytest.mark.parametrize("role", list(UserRole))
async def test_all_three_roles_can_log_in_and_read_their_profile(
    client: AsyncClient, db_session: AsyncSession, role: UserRole
) -> None:
    user = await create_user(db_session, role)
    access_token = await login(client, user)

    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200
    assert response.json()["role"] == role.value
    assert response.json()["email"] == user.email


async def test_missing_or_invalid_access_token_returns_401(client: AsyncClient) -> None:
    missing = await client.get("/api/v1/users/me")
    invalid = await client.get(
        "/api/v1/users/me", headers={"Authorization": "Bearer invalid-token"}
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"


async def test_operator_is_forbidden_from_admin_users(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    operator = await create_user(db_session, UserRole.OPERATOR)
    access_token = await login(client, operator)

    response = await client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 403


async def test_admin_can_list_suspend_and_change_a_user_role(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    admin = await create_user(db_session, UserRole.ADMIN)
    operator = await create_user(db_session, UserRole.OPERATOR)
    access_token = await login(client, admin)
    headers = {"Authorization": f"Bearer {access_token}"}

    listed = await client.get("/api/v1/admin/users", headers=headers)
    suspended = await client.patch(
        f"/api/v1/admin/users/{operator.id}/status",
        json={"status": "SUSPENDED"},
        headers=headers,
    )
    role_changed = await client.patch(
        f"/api/v1/admin/users/{operator.id}/role",
        json={"role": "PLANNER"},
        headers=headers,
    )

    assert listed.status_code == 200
    assert listed.json()["total"] >= 2
    assert suspended.status_code == 200
    assert suspended.json()["is_active"] is False
    assert suspended.json()["account_status"] == "SUSPENDED"
    suspended_login = await client.post(
        "/api/v1/auth/login",
        json={"email": operator.email, "password": TEST_PASSWORD},
    )
    assert suspended_login.status_code == 403
    assert role_changed.status_code == 200
    assert role_changed.json()["role"] == "PLANNER"


async def test_registration_refresh_profile_update_and_password_change(
    client: AsyncClient,
) -> None:
    email = f"operator.{uuid4().hex}@example.test"
    registered = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Ola",
            "surname": "Operator",
            "email": email,
            "password": TEST_PASSWORD,
            "role": "OPERATOR",
            "department": "Inspection",
        },
    )
    assert registered.status_code == 201, registered.text

    logged_in = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    tokens = logged_in.json()
    refreshed = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    updated = await client.put(
        "/api/v1/users/me",
        json={"name": "Olta", "department": "Night Inspection"},
        headers=headers,
    )
    changed_password = await client.put(
        "/api/v1/users/me/password",
        json={
            "current_password": TEST_PASSWORD,
            "new_password": "SaferRoads!2027",
        },
        headers=headers,
    )

    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"] != tokens["access_token"]
    assert updated.status_code == 200
    assert updated.json()["name"] == "Olta"
    assert updated.json()["department"] == "Night Inspection"
    assert changed_password.status_code == 204


async def test_public_registration_is_operator_only(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Plera",
            "surname": "Planner",
            "email": f"planner.{uuid4().hex}@example.test",
            "password": TEST_PASSWORD,
            "role": "PLANNER",
        },
    )

    assert response.status_code == 422


async def test_deactivated_account_is_terminal(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    admin = await create_user(db_session, UserRole.ADMIN)
    operator = await create_user(db_session, UserRole.OPERATOR)
    token = await login(client, admin)
    headers = {"Authorization": f"Bearer {token}"}

    deactivated = await client.patch(
        f"/api/v1/admin/users/{operator.id}/status",
        json={"status": "DEACTIVATED"},
        headers=headers,
    )
    reactivation = await client.patch(
        f"/api/v1/admin/users/{operator.id}/status",
        json={"status": "ACTIVE"},
        headers=headers,
    )

    assert deactivated.status_code == 200
    assert deactivated.json()["account_status"] == "DEACTIVATED"
    assert reactivation.status_code == 400
