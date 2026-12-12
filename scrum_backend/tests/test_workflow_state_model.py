import uuid

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session

from app.models.enums import StateCategory
from app.models.project import Project
from app.models.sprint import WorkflowState


def test_workflow_state_persists_with_documented_fields_and_defaults():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    WorkflowState.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        session.add(project)
        session.flush()

        state = WorkflowState(project_id=project.id, name="To Do")
        session.add(state)
        session.commit()

        assert isinstance(state.id, uuid.UUID)
        assert state.project_id == project.id
        assert state.name == "To Do"
        assert state.category is StateCategory.TO_DO
        assert state.position == 0

    columns = WorkflowState.__table__.c
    assert columns.project_id.nullable is False
    assert columns.project_id.index is True
    assert {
        foreign_key.target_fullname for foreign_key in columns.project_id.foreign_keys
    } == {"projects.id"}
    assert columns.name.type.length == 50
    assert columns.category.nullable is False
    assert columns.position.nullable is False

    engine.dispose()


def test_deleting_project_cascades_to_workflow_states():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Project.__table__.create(engine)
    WorkflowState.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        session.add(project)
        session.flush()

        state = WorkflowState(project_id=project.id, name="To Do")
        session.add(state)
        session.commit()
        state_id = state.id

        session.delete(project)
        session.commit()

        assert (
            session.scalar(
                select(WorkflowState.id).where(WorkflowState.id == state_id)
            )
            is None
        )

    engine.dispose()
