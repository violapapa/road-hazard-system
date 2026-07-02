from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, false, func, true
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import MapStyle
from app.infrastructure.database.base import Base
from app.infrastructure.database.types import MAP_STYLE_DB_ENUM

if TYPE_CHECKING:
    from app.infrastructure.database.models.user import UserModel


class UserPreferenceModel(Base):
    """Per-user presentation and notification preferences."""

    __tablename__ = "user_preferences"

    user_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id"),
        primary_key=True,
    )
    dark_mode: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    default_map_style: Mapped[MapStyle | None] = mapped_column(
        MAP_STYLE_DB_ENUM,
        nullable=True,
        default=MapStyle.TOPOGRAPHIC,
        server_default=MapStyle.TOPOGRAPHIC.value,
    )
    notifications_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["UserModel"] = relationship(back_populates="preferences")
