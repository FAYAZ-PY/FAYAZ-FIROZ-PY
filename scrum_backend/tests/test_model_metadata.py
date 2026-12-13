import subprocess
import sys
from pathlib import Path


def test_importing_models_package_registers_all_phase_one_tables():
    backend_dir = Path(__file__).resolve().parents[1]
    script = (
        "from app.db.session import Base\n"
        "import app.models\n"
        "print(','.join(sorted(Base.metadata.tables)))"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        check=True,
        cwd=backend_dir,
        text=True,
    )

    tables = set(result.stdout.strip().split(","))

    assert {
        "users",
        "projects",
        "project_members",
        "sprints",
        "workflow_states",
        "work_items",
        "comments",
        "attachments",
    } <= tables
