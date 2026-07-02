from enum import StrEnum
from unittest import TestCase

from sqlalchemy import Enum as SQLAlchemyEnum

from app.domain.enums import (
    MapStyle,
    SeverityLevel,
    TicketStatus,
    UserRole,
    VideoStatus,
)
from app.infrastructure.database.types import (
    MAP_STYLE_DB_ENUM,
    SEVERITY_LEVEL_DB_ENUM,
    TICKET_STATUS_DB_ENUM,
    USER_ROLE_DB_ENUM,
    VIDEO_STATUS_DB_ENUM,
)


class DomainEnumTests(TestCase):
    def test_domain_enums_have_the_roadmap_values(self) -> None:
        expected_values = {
            UserRole: ("OPERATOR", "PLANNER", "ADMIN"),
            VideoStatus: (
                "PENDING",
                "EXTRACTING",
                "INFERENCE",
                "COMPLETED",
                "FAILED",
            ),
            SeverityLevel: ("LOW", "MEDIUM", "HIGH"),
            TicketStatus: ("OPEN", "IN_REVIEW", "RESOLVED"),
            MapStyle: ("SATELLITE", "TOPOGRAPHIC"),
        }

        for enum_type, values in expected_values.items():
            with self.subTest(enum_type=enum_type.__name__):
                self.assertTrue(issubclass(enum_type, StrEnum))
                self.assertEqual(tuple(member.value for member in enum_type), values)


class DatabaseEnumTests(TestCase):
    def test_database_enums_are_native_and_strict(self) -> None:
        expected_types: tuple[tuple[SQLAlchemyEnum, str, tuple[str, ...]], ...] = (
            (
                USER_ROLE_DB_ENUM,
                "user_role",
                ("OPERATOR", "PLANNER", "ADMIN"),
            ),
            (
                VIDEO_STATUS_DB_ENUM,
                "video_status",
                (
                    "PENDING",
                    "EXTRACTING",
                    "INFERENCE",
                    "COMPLETED",
                    "FAILED",
                ),
            ),
            (
                SEVERITY_LEVEL_DB_ENUM,
                "severity_level",
                ("LOW", "MEDIUM", "HIGH"),
            ),
            (
                TICKET_STATUS_DB_ENUM,
                "ticket_status",
                ("OPEN", "IN_REVIEW", "RESOLVED"),
            ),
            (
                MAP_STYLE_DB_ENUM,
                "map_style",
                ("SATELLITE", "TOPOGRAPHIC"),
            ),
        )

        for db_enum, name, values in expected_types:
            with self.subTest(name=name):
                self.assertTrue(db_enum.native_enum)
                self.assertTrue(db_enum.validate_strings)
                self.assertEqual(db_enum.name, name)
                self.assertEqual(tuple(db_enum.enums), values)
