import uuid
from datetime import timezone

import pytest
from sqlalchemy import Column, MetaData, Table, create_engine, event, select
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.enums import WorkItemPriority, WorkItemType
from app.models.project import Project
from app.models.sprint import Sprint, WorkflowState
from app.models.user import User
from app.models.work_item import WorkItem


def test_work_item_persists_with_required_references_and_fields():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Project.__table__.create(engine)
    User.__table__.create(engine)
    Sprint.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(
            email="reporter@example.com",
            password_hash="hash",
            full_name="Reporter",
        )
        session.add_all([project, reporter])
        session.flush()

        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()

        work_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Example story",
            status_id=status.id,
            reporter_id=reporter.id,
        )
        session.add(work_item)
        session.commit()

        assert isinstance(work_item.id, uuid.UUID)
        assert work_item.project_id == project.id
        assert work_item.status_id == status.id
        assert work_item.reporter_id == reporter.id
        assert work_item.ticket_key == "EXAMPLE-1"
        assert work_item.title == "Example story"
        assert work_item.created_at is not None
        assert work_item.updated_at is not None

    columns = WorkItem.__table__.c
    for column_name, target in (
        ("project_id", "projects.id"),
        ("status_id", "workflow_states.id"),
        ("reporter_id", "users.id"),
    ):
        column = columns[column_name]
        assert column.nullable is False
        assert {foreign_key.target_fullname for foreign_key in column.foreign_keys} == {
            target
        }

    assert columns.ticket_key.nullable is False
    assert columns.ticket_key.type.length == 20
    assert columns.ticket_key.unique is True
    assert columns.ticket_key.index is True
    assert columns.title.nullable is False
    assert columns.title.type.length == 255

    for column_name in ("created_at", "updated_at"):
        column = columns[column_name]
        assert column.type.timezone is True
        assert column.default.arg(None).tzinfo is timezone.utc

    engine.dispose()


def test_work_item_ticket_key_must_be_unique():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    User.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(
            email="reporter@example.com",
            password_hash="hash",
            full_name="Reporter",
        )
        session.add_all([project, reporter])
        session.flush()

        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()

        session.add(
            WorkItem(
                project_id=project.id,
                ticket_key="EXAMPLE-1",
                title="First work item",
                status_id=status.id,
                reporter_id=reporter.id,
            )
        )
        session.commit()

        session.add(
            WorkItem(
                project_id=project.id,
                ticket_key="EXAMPLE-1",
                title="Duplicate work item",
                status_id=status.id,
                reporter_id=reporter.id,
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

    engine.dispose()


def test_work_item_defaults_type_and_priority():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    User.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(
            email="reporter@example.com",
            password_hash="hash",
            full_name="Reporter",
        )
        session.add_all([project, reporter])
        session.flush()

        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()

        work_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Example story",
            status_id=status.id,
            reporter_id=reporter.id,
        )
        session.add(work_item)
        session.commit()

        assert work_item.item_type is WorkItemType.STORY
        assert work_item.priority is WorkItemPriority.MEDIUM

    engine.dispose()


def test_work_item_description_and_story_points_may_be_omitted():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    User.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(
            email="reporter@example.com",
            password_hash="hash",
            full_name="Reporter",
        )
        session.add_all([project, reporter])
        session.flush()

        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()

        work_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Example story",
            status_id=status.id,
            reporter_id=reporter.id,
        )
        session.add(work_item)
        session.commit()

        assert work_item.description is None
        assert work_item.story_points is None

    assert WorkItem.__table__.c.description.nullable is True
    assert WorkItem.__table__.c.story_points.nullable is True
    assert WorkItem.__table__.c.status_id.nullable is False

    engine.dispose()


def test_parent_and_children_work_item_relationships_are_traversable():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    User.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(
            email="reporter@example.com",
            password_hash="hash",
            full_name="Reporter",
        )
        session.add_all([project, reporter])
        session.flush()

        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()

        parent = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Parent story",
            status_id=status.id,
            reporter_id=reporter.id,
        )
        child = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-2",
            title="Child task",
            status_id=status.id,
            reporter_id=reporter.id,
            parent=parent,
        )
        session.add_all([parent, child])
        session.commit()

        assert child.parent_id == parent.id
        assert child.parent is parent
        assert parent.children == [child]

    assert WorkItem.__table__.c.parent_id.nullable is True
    assert {
        foreign_key.target_fullname
        for foreign_key in WorkItem.__table__.c.parent_id.foreign_keys
    } == {"work_items.id"}

    engine.dispose()


def test_deleting_project_cascades_to_work_items():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    workflow_states = Table(
        "workflow_states",
        MetaData(),
        Column("id", UUID(as_uuid=True), primary_key=True),
    )
    Project.__table__.create(engine)
    User.__table__.create(engine)
    Sprint.__table__.create(engine)
    workflow_states.create(engine)
    WorkItem.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(
            email="reporter@example.com",
            password_hash="hash",
            full_name="Reporter",
        )
        session.add_all([project, reporter])
        session.flush()

        status_id = uuid.uuid4()
        session.execute(workflow_states.insert().values(id=status_id))
        work_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Example story",
            status_id=status_id,
            reporter_id=reporter.id,
        )
        session.add(work_item)
        session.commit()

        session.delete(project)
        session.commit()

        assert session.scalar(select(WorkItem.id)) is None

    engine.dispose()


def test_assignee_and_sprint_foreign_keys_are_optional_with_set_null():
    columns = WorkItem.__table__.c

    for column_name, target in (
        ("assignee_id", "users.id"),
        ("sprint_id", "sprints.id"),
    ):
        column = columns[column_name]
        assert column.nullable is True
        foreign_key = next(iter(column.foreign_keys))
        assert foreign_key.target_fullname == target
        assert foreign_key.ondelete == "SET NULL"


def test_work_item_relationships_resolve_related_records():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    User.__table__.create(engine)
    Sprint.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(
            email="reporter@example.com",
            password_hash="hash",
            full_name="Reporter",
        )
        assignee = User(
            email="assignee@example.com",
            password_hash="hash",
            full_name="Assignee",
        )
        session.add_all([project, reporter, assignee])
        session.flush()

        sprint = Sprint(project_id=project.id, name="Sprint 1")
        status = WorkflowState(project_id=project.id, name="To Do")
        session.add_all([sprint, status])
        session.flush()

        assigned_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Assigned story",
            status_id=status.id,
            reporter_id=reporter.id,
            assignee_id=assignee.id,
            sprint_id=sprint.id,
        )
        unassigned_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-2",
            title="Unassigned story",
            status_id=status.id,
            reporter_id=reporter.id,
        )
        session.add_all([assigned_item, unassigned_item])
        session.commit()

        session.expire(assigned_item)
        assert assigned_item.project == project
        assert assigned_item.status_state == status
        assert assigned_item.reporter == reporter
        assert assigned_item.assignee == assignee
        assert assigned_item.sprint == sprint

        session.expire(unassigned_item)
        assert unassigned_item.assignee is None
        assert unassigned_item.sprint is None

    engine.dispose()


def test_work_item_lookup_and_composite_indexes_are_defined():
    indexes = {
        index.name: [column.name for column in index.columns]
        for index in WorkItem.__table__.indexes
    }

    assert indexes["idx_workitem_project_sprint"] == ["project_id", "sprint_id"]
    assert indexes["idx_workitem_status_priority"] == ["status_id", "priority"]
    for column_name in (
        "project_id",
        "status_id",
        "assignee_id",
        "sprint_id",
        "parent_id",
    ):
        assert any(
            indexed_columns == [column_name]
            for indexed_columns in indexes.values()
        )


def test_deleting_parent_work_item_cascades_to_children():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Project.__table__.create(engine)
    User.__table__.create(engine)
    Sprint.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(
            email="reporter@example.com",
            password_hash="hash",
            full_name="Reporter",
        )
        session.add_all([project, reporter])
        session.flush()

        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()

        parent = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Parent story",
            status_id=status.id,
            reporter_id=reporter.id,
        )
        child = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-2",
            title="Child task",
            status_id=status.id,
            reporter_id=reporter.id,
            parent=parent,
        )
        session.add_all([parent, child])
        session.commit()
        child_id = child.id

        session.delete(parent)
        session.commit()

        assert session.scalar(select(WorkItem.id).where(WorkItem.id == child_id)) is None

    engine.dispose()
