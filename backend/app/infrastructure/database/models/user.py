from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, String, false, func, true
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import UserRole
from app.infrastructure.database.base import Base
from app.infrastructure.database.types import USER_ROLE_DB_ENUM

if TYPE_CHECKING:
    from app.infrastructure.database.models.profile import (
        AdminProfileModel,
        OperatorProfileModel,
        PlannerProfileModel,
    )
    from app.infrastructure.database.models.preference import UserPreferenceModel
    from app.infrastructure.database.models.notification import NotificationModel
    from app.infrastructure.database.models.ticket import SupportTicketModel
    from app.infrastructure.database.models.video import VehicleModel, VideoUploadModel


class UserModel(Base):
    """Persistence model for the base users table."""

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    surname: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(USER_ROLE_DB_ENUM, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true(),
    )
    is_deactivated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    operator_profile: Mapped["OperatorProfileModel | None"] = relationship(
        back_populates="user",
        uselist=False,
    )
    planner_profile: Mapped["PlannerProfileModel | None"] = relationship(
        back_populates="user",
        uselist=False,
    )
    admin_profile: Mapped["AdminProfileModel | None"] = relationship(
        back_populates="user",
        uselist=False,
    )
    preferences: Mapped["UserPreferenceModel | None"] = relationship(
        back_populates="user",
        uselist=False,
    )
    vehicles: Mapped[list["VehicleModel"]] = relationship(back_populates="operator")
    video_uploads: Mapped[list["VideoUploadModel"]] = relationship(
        back_populates="operator"
    )
    notifications: Mapped[list["NotificationModel"]] = relationship(
        back_populates="user"
    )
    support_tickets: Mapped[list["SupportTicketModel"]] = relationship(
        back_populates="reporter"
    )
