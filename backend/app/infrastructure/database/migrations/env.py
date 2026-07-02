from asyncio import run
from logging.config import fileConfig
from typing import Any

from alembic import context
from geoalchemy2 import alembic_helpers
from sqlalchemy import Connection, pool, text
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.config import get_settings
from app.infrastructure.database.base import Base
from app.infrastructure.database import models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

EXTENSION_TABLES_QUERY = text(
    """
    SELECT namespace.nspname, relation.relname
    FROM pg_depend AS dependency
    JOIN pg_extension AS extension
      ON extension.oid = dependency.refobjid
    JOIN pg_class AS relation
      ON relation.oid = dependency.objid
    JOIN pg_namespace AS namespace
      ON namespace.oid = relation.relnamespace
    WHERE dependency.refclassid = 'pg_extension'::regclass
      AND dependency.classid = 'pg_class'::regclass
      AND dependency.deptype = 'e'
      AND relation.relkind IN ('r', 'p')
    """
)


def get_database_url() -> str:
    return str(get_settings().database_url)


def configure_context(**kwargs: Any) -> None:
    context.configure(
        target_metadata=target_metadata,
        compare_type=True,
        process_revision_directives=alembic_helpers.writer,
        **kwargs,
    )


def get_extension_tables(connection: Connection) -> set[tuple[str, str]]:
    return {
        (schema, table) for schema, table in connection.execute(EXTENSION_TABLES_QUERY)
    }


def build_include_name(extension_tables: set[tuple[str, str]]):
    extension_table_names = {table for _, table in extension_tables}

    def include_name(
        name: str | None,
        object_type: str,
        _parent_names: dict[str, str | None],
    ) -> bool:
        if object_type == "table" and name in extension_table_names:
            return False

        return True

    return include_name


def build_include_object(extension_tables: set[tuple[str, str]]):
    extension_table_names = {table for _, table in extension_tables}

    def include_object(
        obj: Any,
        name: str | None,
        object_type: str,
        reflected: bool,
        _compare_to: Any,
    ) -> bool:
        if not alembic_helpers.include_object(
            obj,
            name,
            object_type,
            reflected,
            _compare_to,
        ):
            return False

        if not reflected:
            return True

        owning_table = obj if object_type == "table" else getattr(obj, "table", None)
        if owning_table is None:
            return True

        table_name = owning_table.name
        schema = owning_table.schema

        if schema is None:
            return table_name not in extension_table_names

        return (schema, table_name) not in extension_tables

    return include_object


def run_migrations_offline() -> None:
    """Run migrations without creating a database connection."""

    configure_context(
        url=get_database_url(),
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_sync_migrations(connection: Connection) -> None:
    extension_tables = get_extension_tables(connection)
    # Catalog inspection starts SQLAlchemy's implicit transaction. End that
    # read-only transaction so Alembic owns and commits the migration one.
    connection.commit()
    configure_context(
        connection=connection,
        include_name=build_include_name(extension_tables),
        include_object=build_include_object(extension_tables),
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations through SQLAlchemy's async PostgreSQL engine."""

    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_database_url()

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(run_sync_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run(run_migrations_online())
