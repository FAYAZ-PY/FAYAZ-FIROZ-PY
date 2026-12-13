import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def test_autogenerate_creates_initial_revision_for_registered_models():
    backend_dir = Path(__file__).resolve().parents[1]

    with tempfile.TemporaryDirectory() as temporary_directory:
        temporary_path = Path(temporary_directory)
        migration_directory = temporary_path / "alembic"
        migration_directory.mkdir()
        shutil.copy2(backend_dir / "alembic" / "env.py", migration_directory)
        shutil.copy2(
            backend_dir / "alembic" / "script.py.mako", migration_directory
        )
        (migration_directory / "versions").mkdir()

        config_path = temporary_path / "alembic.ini"
        config_text = (backend_dir / "alembic.ini").read_text(encoding="utf-8")
        config_text = config_text.replace(
            "script_location = %(here)s/alembic",
            f"script_location = {migration_directory.as_posix()}",
        )
        config_path.write_text(config_text, encoding="utf-8")

        database_path = (temporary_path / "migration.db").as_posix()
        environment = os.environ.copy()
        environment["DATABASE_URL"] = f"sqlite:///{database_path}"

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                str(config_path),
                "revision",
                "--autogenerate",
                "-m",
                "0001_initial_schema",
            ],
            check=False,
            cwd=backend_dir,
            env=environment,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"

        revisions = list((migration_directory / "versions").glob("*.py"))
        assert len(revisions) == 1
        revision_content = revisions[0].read_text(encoding="utf-8")

        for table_name in (
            "users",
            "projects",
            "project_members",
            "sprints",
            "workflow_states",
            "work_items",
            "comments",
            "attachments",
        ):
            assert f"'{table_name}'" in revision_content
