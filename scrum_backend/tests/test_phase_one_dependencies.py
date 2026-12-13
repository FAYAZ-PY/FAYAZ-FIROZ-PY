import importlib
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
RUNTIME_MODULES = {
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "sqlalchemy": "sqlalchemy",
    "pydantic": "pydantic",
    "alembic": "alembic",
    "psycopg2-binary": "psycopg2",
}


def test_phase_one_runtime_packages_are_declared():
    requirements = (BACKEND_DIR / "requirements.txt").read_text(
        encoding="utf-8"
    )
    declared_packages = {
        line.strip().split(">=", maxsplit=1)[0].split("[", maxsplit=1)[0].lower()
        for line in requirements.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }

    assert set(RUNTIME_MODULES).issubset(declared_packages)


def test_phase_one_runtime_packages_are_importable():
    for module_name in RUNTIME_MODULES.values():
        importlib.import_module(module_name)
