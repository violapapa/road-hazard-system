from unittest import TestCase

from sqlalchemy import Boolean, DateTime, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects import postgresql

from app.infrastructure.database.models import UserModel
from app.infrastructure.database.types import USER_ROLE_DB_ENUM


class UserModelTests(TestCase):
    def test_users_table_matches_the_erd(self) -> None:
        table = UserModel.__table__

        self.assertEqual(table.name, "users")
        self.assertEqual(
            tuple(table.columns.keys()),
            (
                "id",
                "name",
                "surname",
                "email",
                "password_hash",
                "role",
                "is_active",
                "is_deactivated",
                "created_at",
                "last_login_at",
            ),
        )

        self.assertIsInstance(table.c.id.type, PostgreSQLUUID)
        self.assertTrue(table.c.id.primary_key)
        self.assertFalse(table.c.id.nullable)

        expected_lengths = {
            "name": 100,
            "surname": 100,
            "email": 255,
            "password_hash": 255,
        }
        for column_name, length in expected_lengths.items():
            with self.subTest(column=column_name):
                column = table.c[column_name]
                self.assertIsInstance(column.type, String)
                self.assertEqual(column.type.length, length)
                self.assertFalse(column.nullable)

        self.assertIs(table.c.role.type, USER_ROLE_DB_ENUM)
        self.assertFalse(table.c.role.nullable)
        self.assertIsInstance(table.c.is_active.type, Boolean)
        self.assertFalse(table.c.is_active.nullable)

        self.assertIsInstance(table.c.created_at.type, DateTime)
        self.assertTrue(table.c.created_at.type.timezone)
        self.assertFalse(table.c.created_at.nullable)
        self.assertIsNotNone(table.c.created_at.server_default)

        self.assertIsInstance(table.c.last_login_at.type, DateTime)
        self.assertTrue(table.c.last_login_at.type.timezone)
        self.assertTrue(table.c.last_login_at.nullable)

    def test_email_has_the_named_unique_constraint(self) -> None:
        unique_constraints = {
            constraint.name: tuple(column.name for column in constraint.columns)
            for constraint in UserModel.__table__.constraints
            if isinstance(constraint, UniqueConstraint)
        }

        self.assertEqual(unique_constraints, {"uq_users_email": ("email",)})

    def test_postgresql_ddl_uses_native_types(self) -> None:
        ddl = str(
            CreateTable(UserModel.__table__).compile(dialect=postgresql.dialect())
        )

        self.assertIn("id UUID NOT NULL", ddl)
        self.assertIn("role user_role NOT NULL", ddl)
        self.assertIn("created_at TIMESTAMP WITH TIME ZONE", ddl)
        self.assertIn("CONSTRAINT pk_users PRIMARY KEY (id)", ddl)
        self.assertIn("CONSTRAINT uq_users_email UNIQUE (email)", ddl)
