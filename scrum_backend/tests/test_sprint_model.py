import uuid
from datetime import timezone

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session

from app.models.enums import SprintStatus
from app.models.project import Project
from app.models.sprint import Sprint


def test_sprint_persists_with_documented_defaults_and_fields():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    Sprint.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        session.add(project)
        session.flush()

        sprint = Sprint(project_id=project.id, name="Sprint 1")
        session.add(sprint)
        session.commit()

        assert isinstance(sprint.id, uuid.UUID)
        assert sprint.project_id == project.id
        assert sprint.status is SprintStatus.PLANNED
        assert sprint.name == "Sprint 1"
        assert sprint.goal is None
        assert sprint.start_date is None
        assert sprint.end_date is None
        assert sprint.created_at is not None

    columns = Sprint.__table__.c
    assert columns.project_id.nullable is False
    assert columns.project_id.index is True
    assert {
        foreign_key.target_fullname for foreign_key in columns.project_id.foreign_keys
    } == {"projects.id"}
    assert columns.name.nullable is False
    assert columns.name.type.length == 100
    assert columns.goal.nullable is True
    assert columns.start_date.nullable is True
    assert columns.end_date.nullable is True
    assert columns.created_at.type.timezone is True
    assert columns.created_at.default.arg(None).tzinfo is timezone.utc

    engine.dispose()


def test_sprints_have_composite_project_status_index():
    indexes = {
        index.name: [column.name for column in index.columns]
        for index in Sprint.__table__.indexes
    }

    assert indexes["idx_sprint_project_status"] == ["project_id", "status"]


def test_deleting_project_cascades_to_its_sprints():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Project.__table__.create(engine)
    Sprint.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        session.add(project)
        session.flush()

        sprint = Sprint(project_id=project.id, name="Sprint 1")
        session.add(sprint)
        session.commit()
        sprint_id = sprint.id

        session.delete(project)
        session.commit()

        assert session.scalar(select(Sprint.id).where(Sprint.id == sprint_id)) is None

    engine.dispose()
