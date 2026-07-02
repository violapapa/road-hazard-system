from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import (
    AuditLogModel,
    HazardClassModel,
    SystemConfigModel,
)


class AdministrationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def config(self) -> tuple[SystemConfigModel, list[HazardClassModel]]:
        config = await self.session.get(SystemConfigModel, 1)
        if config is None:
            raise RuntimeError("System configuration is missing.")
        classes = list(
            (
                await self.session.scalars(
                    select(HazardClassModel).order_by(HazardClassModel.id)
                )
            ).all()
        )
        return config, classes

    async def update_config(
        self, *, admin_id: UUID, values: dict, weights: dict[str, Decimal]
    ) -> tuple[SystemConfigModel, list[HazardClassModel]]:
        config, classes = await self.config()
        for key, value in values.items():
            setattr(config, key, value)
        config.updated_by_user_id = admin_id
        for item in classes:
            if item.code in weights:
                item.weight = weights[item.code]
                item.updated_by_user_id = admin_id
        await self.audit(
            admin_id,
            "SYSTEM_CONFIG_UPDATED",
            "system_config",
            None,
            {
                "class_weights": {key: str(value) for key, value in weights.items()},
                **{key: str(value) for key, value in values.items()},
            },
        )
        await self.session.commit()
        return await self.config()

    async def audit(
        self,
        user_id: UUID,
        action: str,
        entity_type: str | None,
        entity_id: UUID | None,
        details: dict,
    ) -> None:
        self.session.add(
            AuditLogModel(
                user_id=user_id,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                details=details,
            )
        )
        await self.session.flush()

    async def list_audits(
        self,
        *,
        user_id: UUID | None,
        action: str | None,
        date_from: datetime | None,
        date_to: datetime | None,
        offset: int,
        limit: int,
    ) -> tuple[list[AuditLogModel], int]:
        filters = []
        if user_id:
            filters.append(AuditLogModel.user_id == user_id)
        if action:
            filters.append(AuditLogModel.action == action)
        if date_from:
            filters.append(AuditLogModel.created_at >= date_from)
        if date_to:
            filters.append(AuditLogModel.created_at <= date_to)
        total = await self.session.scalar(
            select(func.count()).select_from(AuditLogModel).where(*filters)
        )
        rows = list(
            (
                await self.session.scalars(
                    select(AuditLogModel)
                    .where(*filters)
                    .order_by(AuditLogModel.created_at.desc())
                    .offset(offset)
                    .limit(limit)
                )
            ).all()
        )
        return rows, int(total or 0)
