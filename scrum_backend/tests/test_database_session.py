import importlib


def test_engine_uses_database_url_from_environment(monkeypatch):
    database_url = "sqlite:///:memory:"
    monkeypatch.setenv("DATABASE_URL", database_url)

    session_module = importlib.import_module("app.db.session")

    assert session_module.engine.url.drivername == "sqlite"
    assert session_module.engine.url.database == ":memory:"
    assert session_module.engine.echo is False
