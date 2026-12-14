import os
from pathlib import Path
import subprocess
import sys
import uuid

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

from app.db.session import Base
import app.models


PHASE_ONE_TABLES = {
    "users",
    "projects",
    "project_members",
    "sprints",
    "workflow_states",
    "work_items",
    "comments",
    "attachments",
}


def test_initial_migration_creates_phase_one_schema_in_postgresql():
    test_database_url = os.getenv("TEST_POSTGRESQL_URL")
    if not test_database_url:
        pytest.skip("Set TEST_POSTGRESQL_URL to a disposable PostgreSQL database")

    backend_dir = Path(__file__).resolve().parents[1]
    schema = f"feature10_{uuid.uuid4().hex}"
    test_url = make_url(test_database_url)
    admin_url = test_url.set(
        query={
            key: value
            for key, value in test_url.query.items()
            if key != "options"
        }
    )
    migration_url = admin_url.update_query_dict(
        {"options": f"-csearch_path={schema}"}
    )
    admin_engine = create_engine(admin_url)
    schema_created = False

    try:
        with admin_engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        schema_created = True

        environment = os.environ.copy()
        environment["DATABASE_URL"] = migration_url.render_as_string(
            hide_password=False
        )
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            check=False,
            cwd=backend_dir,
            env=environment,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"

        migration_engine = create_engine(migration_url)
        try:
            database_inspector = inspect(migration_engine)
            actual_tables = set(database_inspector.get_table_names(schema=schema))
            expected_tables = set(Base.metadata.tables)
            assert expected_tables == PHASE_ONE_TABLES
            assert expected_tables <= actual_tables

            expected_foreign_keys = set()
            expected_indexes = set()
            for table in Base.metadata.tables.values():
                for constraint in table.foreign_key_constraints:
                    elements = tuple(constraint.elements)
                    expected_foreign_keys.add(
                        (
                            table.name,
                            tuple(element.parent.name for element in elements),
                            elements[0].column.table.name,
                            tuple(element.column.name for element in elements),
                        )
                    )

                for index in table.indexes:
                    expected_indexes.add(
                        (
                            table.name,
                            index.name,
                            tuple(column.name for column in index.columns),
                            index.unique,
                        )
                    )

            actual_foreign_keys = set()
            actual_indexes = set()
            for table_name in expected_tables:
                for foreign_key in database_inspector.get_foreign_keys(
                    table_name,
                    schema=schema,
                ):
                    actual_foreign_keys.add(
                        (
                            table_name,
                            tuple(foreign_key["constrained_columns"]),
                            foreign_key["referred_table"],
                            tuple(foreign_key["referred_columns"]),
                        )
                    )

                for index in database_inspector.get_indexes(
                    table_name,
                    schema=schema,
                ):
                    actual_indexes.add(
                        (
                            table_name,
                            index["name"],
                            tuple(index["column_names"]),
                            index["unique"],
                        )
                    )

            assert expected_foreign_keys <= actual_foreign_keys
            assert expected_indexes <= actual_indexes
        finally:
            migration_engine.dispose()
    finally:
        if schema_created:
            with admin_engine.begin() as connection:
                connection.execute(
                    text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
                )
        admin_engine.dispose()
