from enum import Enum as PythonEnum
from typing import TypeVar

from sqlalchemy import Enum as SQLAlchemyEnum

from app.domain.enums import (
    MapStyle,
    SeverityLevel,
    TicketStatus,
    UserRole,
    VideoStatus,
)
from app.infrastructure.database.base import Base

EnumType = TypeVar("EnumType", bound=PythonEnum)


def enum_values(enum_type: type[EnumType]) -> list[str]:
    """Persist enum values explicitly instead of relying on member names."""

    return [str(member.value) for member in enum_type]


USER_ROLE_DB_ENUM = SQLAlchemyEnum(
    UserRole,
    name="user_role",
    metadata=Base.metadata,
    native_enum=True,
    validate_strings=True,
    values_callable=enum_values,
)

VIDEO_STATUS_DB_ENUM = SQLAlchemyEnum(
    VideoStatus,
    name="video_status",
    metadata=Base.metadata,
    native_enum=True,
    validate_strings=True,
    values_callable=enum_values,
)

SEVERITY_LEVEL_DB_ENUM = SQLAlchemyEnum(
    SeverityLevel,
    name="severity_level",
    metadata=Base.metadata,
    native_enum=True,
    validate_strings=True,
    values_callable=enum_values,
)

TICKET_STATUS_DB_ENUM = SQLAlchemyEnum(
    TicketStatus,
    name="ticket_status",
    metadata=Base.metadata,
    native_enum=True,
    validate_strings=True,
    values_callable=enum_values,
)

MAP_STYLE_DB_ENUM = SQLAlchemyEnum(
    MapStyle,
    name="map_style",
    metadata=Base.metadata,
    native_enum=True,
    validate_strings=True,
    values_callable=enum_values,
)
