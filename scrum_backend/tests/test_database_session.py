import importlib


def test_engine_uses_database_url_from_environment(monkeypatch):
    database_url = "postgresql://test:test@db.example:5433/test_db"
    monkeypatch.setenv("DATABASE_URL", database_url)

    session_module = importlib.import_module("app.db.session")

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
