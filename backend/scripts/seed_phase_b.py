import argparse
import asyncio
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.domain.enums import MapStyle, UserRole
from app.infrastructure.database.models import (
    AdminProfileModel,
    OperatorProfileModel,
    PlannerProfileModel,
    UserModel,
    UserPreferenceModel,
)
from app.infrastructure.database.session import async_session_factory, engine

LOCAL_DATABASE_HOSTS = {"127.0.0.1", "localhost", "::1"}
NON_AUTHENTICATING_PASSWORD_HASH = "PHASE_B_AUTH_NOT_IMPLEMENTED"


@dataclass(frozen=True, slots=True)
class SeedUser:
    name: str
    surname: str
    email: str
    role: UserRole


SEED_USERS = (
    SeedUser("Arta", "Admin", "admin.phaseb@example.test", UserRole.ADMIN),
    SeedUser(
        "Olti",
        "Operator",
        "operator.phaseb@example.test",
        UserRole.OPERATOR,
    ),
    SeedUser(
        "Plera",
        "Planner",
        "planner.phaseb@example.test",
        UserRole.PLANNER,
    ),
)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create local verification users and role profiles.",
    )
    parser.add_argument(
        "--allow-non-local",
        action="store_true",
        help="Allow execution against a non-local database host.",
    )
    return parser.parse_args()


def assert_safe_database(allow_non_local: bool) -> None:
    database_url = make_url(str(get_settings().database_url))

    if database_url.host not in LOCAL_DATABASE_HOSTS and not allow_non_local:
        raise RuntimeError(
            "Refusing to seed a non-local database. "
            "Pass --allow-non-local only when this is intentional."
        )


async def ensure_role_profile(session: AsyncSession, user: UserModel) -> None:
    profile_by_role = {
        UserRole.ADMIN: AdminProfileModel,
        UserRole.OPERATOR: OperatorProfileModel,
        UserRole.PLANNER: PlannerProfileModel,
    }
    profile_type = profile_by_role[user.role]

    if await session.get(profile_type, user.id) is None:
        profile = profile_type(user_id=user.id)
        if isinstance(profile, OperatorProfileModel):
            profile.department = "Road Operations"
        session.add(profile)


async def seed_user(
    session: AsyncSession,
    seed: SeedUser,
) -> tuple[UserModel, bool]:
    user = await session.scalar(select(UserModel).where(UserModel.email == seed.email))
    created = user is None

    if user is None:
        user = UserModel(
            name=seed.name,
            surname=seed.surname,
            email=seed.email,
            password_hash=NON_AUTHENTICATING_PASSWORD_HASH,
            role=seed.role,
        )
        session.add(user)
        await session.flush()
    elif user.role is not seed.role:
        raise RuntimeError(
            f"Seed email {seed.email!r} already exists with role {user.role.value}."
        )

    await ensure_role_profile(session, user)

    if await session.get(UserPreferenceModel, user.id) is None:
        session.add(
            UserPreferenceModel(
                user_id=user.id,
                dark_mode=False,
                default_map_style=MapStyle.TOPOGRAPHIC,
                notifications_enabled=True,
            )
        )

    return user, created


async def run_seed() -> None:
    results: list[tuple[UserModel, bool]] = []

    try:
        async with async_session_factory.begin() as session:
            for seed in SEED_USERS:
                results.append(await seed_user(session, seed))
    finally:
        await engine.dispose()

    for user, created in results:
        action = "created" if created else "already exists"
        print(f"{user.role.value}: {user.email} ({action})")

    print(
        "Seed complete. Run scripts.seed_phase_c afterwards to assign "
        "authenticating local passwords."
    )


def main() -> None:
    arguments = parse_arguments()
    assert_safe_database(arguments.allow_non_local)
    asyncio.run(run_seed())


if __name__ == "__main__":
    main()
