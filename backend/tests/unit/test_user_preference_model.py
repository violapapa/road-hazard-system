from unittest import TestCase

from sqlalchemy import Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import configure_mappers

from app.domain.enums import MapStyle
from app.infrastructure.database.models import UserModel, UserPreferenceModel
from app.infrastructure.database.types import MAP_STYLE_DB_ENUM


class UserPreferenceModelTests(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        configure_mappers()

    def test_user_preferences_matches_the_erd(self) -> None:
        table = UserPreferenceModel.__table__

        self.assertEqual(table.name, "user_preferences")
        self.assertEqual(
            tuple(table.columns.keys()),
            (
                "user_id",
                "dark_mode",
                "default_map_style",
                "notifications_enabled",
                "updated_at",
            ),
        )

        user_id = table.c.user_id
        self.assertIsInstance(user_id.type, PostgreSQLUUID)
        self.assertTrue(user_id.primary_key)
        self.assertFalse(user_id.nullable)
        self.assertEqual(
            {foreign_key.target_fullname for foreign_key in user_id.foreign_keys},
            {"users.id"},
        )
        self.assertEqual(
            {foreign_key.constraint.name for foreign_key in user_id.foreign_keys},
            {"fk_user_preferences_user_id_users"},
        )

        self.assertIsInstance(table.c.dark_mode.type, Boolean)
        self.assertFalse(table.c.dark_mode.nullable)
        self.assertEqual(str(table.c.dark_mode.server_default.arg), "false")

        self.assertIs(table.c.default_map_style.type, MAP_STYLE_DB_ENUM)
        self.assertTrue(table.c.default_map_style.nullable)
        self.assertEqual(
            str(table.c.default_map_style.server_default.arg),
            MapStyle.TOPOGRAPHIC.value,
        )

        self.assertIsInstance(table.c.notifications_enabled.type, Boolean)
        self.assertFalse(table.c.notifications_enabled.nullable)
        self.assertEqual(
            str(table.c.notifications_enabled.server_default.arg),
            "true",
        )

        self.assertIsInstance(table.c.updated_at.type, DateTime)
        self.assertTrue(table.c.updated_at.type.timezone)
        self.assertFalse(table.c.updated_at.nullable)
        self.assertIsNotNone(table.c.updated_at.server_default)

    def test_user_preferences_relationship_is_one_to_one(self) -> None:
        self.assertFalse(UserModel.preferences.property.uselist)
