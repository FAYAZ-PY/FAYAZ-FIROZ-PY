import importlib
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from sqlalchemy import Integer
from sqlalchemy.orm import Mapped, mapped_column


def test_engine_uses_database_url_from_environment(monkeypatch):
    database_url = "postgresql://test:test@db.example:5433/test_db"
    monkeypatch.setenv("DATABASE_URL", database_url)

    session_module = importlib.reload(importlib.import_module("app.db.session"))

    assert session_module.engine.url.drivername == "postgresql"
    assert session_module.engine.url.username == "test"
    assert session_module.engine.url.password == "test"
    assert session_module.engine.url.host == "db.example"
    assert session_module.engine.url.port == 5433
    assert session_module.engine.url.database == "test_db"
    assert session_module.engine.echo is False


def test_engine_uses_local_database_url_when_environment_is_unset(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    session_module = importlib.reload(importlib.import_module("app.db.session"))

    assert session_module.engine.url.drivername == "postgresql"
    assert session_module.engine.url.username == "postgres"
    assert session_module.engine.url.password == "postgres"
    assert session_module.engine.url.host == "localhost"
    assert session_module.engine.url.port == 5432
    assert session_module.engine.url.database == "scrum_db"


def test_engine_uses_documented_connection_pool_settings(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/scrum_db",
    )

    session_module = importlib.reload(importlib.import_module("app.db.session"))
    pool = session_module.engine.pool

    assert pool.size() == 10
    assert pool._max_overflow == 20
    assert pool._recycle == 1800
    assert pool._pre_ping is True


def test_engine_can_be_created_with_sqlite_url_for_migration_verification():
    environment = os.environ.copy()
    environment["DATABASE_URL"] = "sqlite:///:memory:"

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from app.db.session import engine; "
            "assert engine.url.drivername == 'sqlite'",
        ],
        capture_output=True,
        check=False,
        cwd=Path(__file__).resolve().parents[1],
        env=environment,
        text=True,
    )

    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"


def test_get_db_yields_and_closes_session_after_request(monkeypatch):
    session_module = importlib.import_module("app.db.session")
    db_session = Mock()
    monkeypatch.setattr(session_module, "SessionLocal", Mock(return_value=db_session))

    dependency = session_module.get_db()

    assert next(dependency) is db_session
    with pytest.raises(StopIteration):
        next(dependency)
    db_session.close.assert_called_once_with()


def test_get_db_closes_session_when_request_raises(monkeypatch):
    session_module = importlib.import_module("app.db.session")
    db_session = Mock()
    monkeypatch.setattr(session_module, "SessionLocal", Mock(return_value=db_session))

    dependency = session_module.get_db()
    assert next(dependency) is db_session

    with pytest.raises(RuntimeError, match="request failed"):
        dependency.throw(RuntimeError("request failed"))

    db_session.close.assert_called_once_with()


def test_orm_model_table_is_registered_on_shared_base_metadata():
    session_module = importlib.import_module("app.db.session")

    class MetadataProbe(session_module.Base):
        __tablename__ = "metadata_probe"

        id: Mapped[int] = mapped_column(Integer, primary_key=True)

    assert MetadataProbe.__table__ is session_module.Base.metadata.tables["metadata_probe"]
