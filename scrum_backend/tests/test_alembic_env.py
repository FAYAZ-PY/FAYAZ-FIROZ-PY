from contextlib import contextmanager, nullcontext
from pathlib import Path
import runpy

import alembic
import sqlalchemy
from sqlalchemy.pool import NullPool

from app.db.session import Base, DATABASE_URL


def test_online_migrations_use_application_metadata_nullpool_and_transaction(
    monkeypatch,
):
    backend_dir = Path(__file__).resolve().parents[1]
    migration_state = {}

    class Config:
        config_file_name = None
        config_ini_section = "alembic"

        def get_section(self, section, default=None):
            return {"sqlalchemy.url": "sqlite:///:memory:"}

        def set_main_option(self, key, value):
            migration_state["database_url"] = value

    class MigrationContext:
        config = Config()

        def is_offline_mode(self):
            return False

        def configure(self, **kwargs):
            migration_state["configuration"] = kwargs

        @contextmanager
        def begin_transaction(self):
            migration_state["in_transaction"] = True
            try:
                yield
            finally:
                migration_state["in_transaction"] = False

        def run_migrations(self):
            assert migration_state["in_transaction"] is True
            migration_state["migrations_ran"] = True

    class MigrationEngine:
        def connect(self):
            return nullcontext("migration connection")

    def create_migration_engine(configuration, prefix, poolclass):
        migration_state["poolclass"] = poolclass
        migration_state["database_url"] = configuration["sqlalchemy.url"]
        return MigrationEngine()

    monkeypatch.setattr(alembic, "context", MigrationContext())
    monkeypatch.setattr(
        sqlalchemy, "engine_from_config", create_migration_engine
    )

    namespace = runpy.run_path(str(backend_dir / "alembic" / "env.py"))

    assert namespace["target_metadata"] is Base.metadata
    assert migration_state["configuration"]["target_metadata"] is Base.metadata
    assert migration_state["poolclass"] is NullPool
    assert migration_state["database_url"] == DATABASE_URL
    assert migration_state["migrations_ran"] is True
    assert migration_state["in_transaction"] is False
