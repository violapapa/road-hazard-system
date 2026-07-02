"""Create or upgrade local seed users with authenticating passwords."""

import asyncio
import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.domain.entities.user import NewUser
from app.domain.enums import AccountStatus, UserRole
from app.infrastructure.database.repositories import UserRepository
from app.infrastructure.database.session import async_session_factory, engine
from app.infrastructure.security import PasswordHasher
from scripts.seed_phase_b import LOCAL_DATABASE_HOSTS, SEED_USERS

PASSWORD_ENV_BY_ROLE = {
    UserRole.ADMIN: "SEED_ADMIN_PASSWORD",
    UserRole.OPERATOR: "SEED_OPERATOR_PASSWORD",
    UserRole.PLANNER: "SEED_PLANNER_PASSWORD",
}


def load_passwords() -> dict[UserRole, str]:
    env_file_values = dotenv_values(Path(__file__).resolve().parents[2] / ".env")
    passwords: dict[UserRole, str] = {}
    missing: list[str] = []
    for role, variable in PASSWORD_ENV_BY_ROLE.items():
        password = os.getenv(variable) or env_file_values.get(variable)
        if password:
            if len(password) < 12:
                raise RuntimeError(f"{variable} must contain at least 12 characters.")
            if len(password.encode("utf-8")) > 72:
                raise RuntimeError(f"{variable} must not exceed 72 UTF-8 bytes.")
            passwords[role] = password
        else:
            missing.append(variable)
    if missing:
        raise RuntimeError(
            "Set the local seed password variables before running this script: "
            + ", ".join(missing)
        )
    if len(set(passwords.values())) != len(passwords):
        raise RuntimeError("Each local seed account must use a unique password.")
    return passwords


def assert_local_database() -> None:
    database_url = make_url(str(get_settings().database_url))
    if database_url.host not in LOCAL_DATABASE_HOSTS:
        raise RuntimeError(
            "Refusing to seed authentication data outside a local database."
        )


async def run_seed() -> None:
    passwords = load_passwords()
    hasher = PasswordHasher()
    try:
        async with async_session_factory() as session:
            repository = UserRepository(session)
            for seed in SEED_USERS:
                user = await repository.get_by_email(seed.email)
                password_hash = hasher.hash(passwords[seed.role])
                if user is None:
                    await repository.create(
                        NewUser(
                            name=seed.name,
                            surname=seed.surname,
                            email=seed.email,
                            password_hash=password_hash,
                            role=seed.role,
                            department=(
                                "Road Operations"
                                if seed.role is UserRole.OPERATOR
                                else None
                            ),
                        )
                    )
                    action = "created"
                else:
                    if user.role is not seed.role:
                        raise RuntimeError(
                            f"{seed.email} already exists with role {user.role.value}."
                        )
                    await repository.update_password(user.id, password_hash)
                    await repository.set_status(user.id, AccountStatus.ACTIVE)
                    action = "updated"
                print(f"{seed.role.value}: {seed.email} ({action})")
            await repository.commit()
    finally:
        await engine.dispose()


def main() -> None:
    assert_local_database()
    asyncio.run(run_seed())


if __name__ == "__main__":
    main()
