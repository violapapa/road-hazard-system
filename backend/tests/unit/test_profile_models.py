from unittest import TestCase

from sqlalchemy import DateTime, String
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import configure_mappers

from app.infrastructure.database.models import (
    AdminProfileModel,
    OperatorProfileModel,
    PlannerProfileModel,
    UserModel,
)


class ProfileModelTests(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        configure_mappers()

    def assert_shared_user_primary_key(self, model: type) -> None:
        user_id = model.__table__.c.user_id

        self.assertIsInstance(user_id.type, PostgreSQLUUID)
        self.assertTrue(user_id.primary_key)
        self.assertFalse(user_id.nullable)
        self.assertEqual(
            {foreign_key.target_fullname for foreign_key in user_id.foreign_keys},
            {"users.id"},
        )
        self.assertEqual(
            {foreign_key.constraint.name for foreign_key in user_id.foreign_keys},
            {f"fk_{model.__tablename__}_user_id_users"},
        )

    def test_operator_profile_matches_the_erd(self) -> None:
        table = OperatorProfileModel.__table__

        self.assertEqual(
            tuple(table.columns.keys()),
            ("user_id", "department", "created_at"),
        )
        self.assert_shared_user_primary_key(OperatorProfileModel)
        self.assertIsInstance(table.c.department.type, String)
        self.assertEqual(table.c.department.type.length, 150)
        self.assertTrue(table.c.department.nullable)
        self.assertIsInstance(table.c.created_at.type, DateTime)
        self.assertTrue(table.c.created_at.type.timezone)
        self.assertFalse(table.c.created_at.nullable)
        self.assertIsNotNone(table.c.created_at.server_default)
        self.assertNotIn("vehicle_id", table.columns)

    def test_planner_profile_has_only_the_shared_user_key(self) -> None:
        table = PlannerProfileModel.__table__

        self.assertEqual(
            tuple(table.columns.keys()),
            ("user_id",),
        )
        self.assert_shared_user_primary_key(PlannerProfileModel)

    def test_admin_profile_matches_the_erd(self) -> None:
        table = AdminProfileModel.__table__

        self.assertEqual(tuple(table.columns.keys()), ("user_id", "last_audit_date"))
        self.assert_shared_user_primary_key(AdminProfileModel)
        self.assertIsInstance(table.c.last_audit_date.type, DateTime)
        self.assertTrue(table.c.last_audit_date.type.timezone)
        self.assertTrue(table.c.last_audit_date.nullable)

    def test_user_side_relationships_are_one_to_one(self) -> None:
        for relationship_name in (
            "operator_profile",
            "planner_profile",
            "admin_profile",
        ):
            with self.subTest(relationship=relationship_name):
                relationship_property = getattr(UserModel, relationship_name).property
                self.assertFalse(relationship_property.uselist)
