from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import UserPreferenceModel


class PreferenceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: UUID) -> UserPreferenceModel:
        model = await self.session.get(UserPreferenceModel, user_id)
        if model is None:
            raise LookupError("User preferences are missing.")
        return model

    async def update(
        self, user_id: UUID, changes: Mapping[str, Any]
    ) -> UserPreferenceModel:
        model = await self.get(user_id)
        for field, value in changes.items():
            setattr(model, field, value)
        model.updated_at = datetime.now(UTC)
        await self.session.commit()
        return model
