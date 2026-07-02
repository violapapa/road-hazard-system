from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base

if TYPE_CHECKING:
    from app.infrastructure.database.models.user import UserModel


class OperatorProfileModel(Base):
    """Role-specific persistence data for an operator."""

    __tablename__ = "operator_profiles"

    user_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id"),
        primary_key=True,
    )
    department: Mapped[str | None] = mapped_column(String(150), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["UserModel"] = relationship(back_populates="operator_profile")


class PlannerProfileModel(Base):
    """Role-specific persistence data for a planner."""

    __tablename__ = "planner_profiles"

    user_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id"),
        primary_key=True,
    )
    user: Mapped["UserModel"] = relationship(back_populates="planner_profile")


class AdminProfileModel(Base):
    """Role-specific persistence data for an administrator."""

    __tablename__ = "admin_profiles"

    user_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id"),
        primary_key=True,
    )
    last_audit_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped["UserModel"] = relationship(back_populates="admin_profile")
