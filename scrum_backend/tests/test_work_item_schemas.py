import uuid
from datetime import datetime

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import WorkItemPriority, WorkItemType
from app.models.interaction import Attachment, Comment
from app.models.project import Project
from app.models.sprint import Sprint, WorkflowState
from app.models.user import User
from app.models.work_item import WorkItem
from app.schemas.auth import UserResponse
from app.schemas.work_item import (
    WorkItemCreate,
    WorkItemDetailResponse,
    WorkItemResponse,
    WorkItemUpdate,
)

def test_work_item_create_applies_defaults_and_accepts_nullable_fields():
    project_id = uuid.uuid4()
    status_id = uuid.uuid4()
    work_item = WorkItemCreate(
        project_id=project_id,
        status_id=status_id,
        title="Create typed contract",
        description=None,
        story_points=None,
        assignee_id=None,
        sprint_id=None,
        parent_id=None,
    )
    assert work_item.project_id == project_id
    assert work_item.status_id == status_id
    assert work_item.title == "Create typed contract"
    assert work_item.description is None
    assert work_item.item_type is WorkItemType.STORY
    assert work_item.priority is WorkItemPriority.MEDIUM
    assert work_item.story_points is None
    assert work_item.assignee_id is None
    assert work_item.sprint_id is None
    assert work_item.parent_id is None

def test_work_item_create_accepts_optional_identifiers_and_enum_values():
    assignee_id = uuid.uuid4()
    sprint_id = uuid.uuid4()
    parent_id = uuid.uuid4()
    work_item = WorkItemCreate(
        project_id=uuid.uuid4(),
        status_id=uuid.uuid4(),
        title="Implement typed contract",
        description="A detailed description",
        item_type=WorkItemType.TASK,
        priority=WorkItemPriority.HIGH,
        story_points=100,
        assignee_id=assignee_id,
        sprint_id=sprint_id,
        parent_id=parent_id,
    )
    assert work_item.item_type is WorkItemType.TASK
    assert work_item.priority is WorkItemPriority.HIGH
    assert work_item.story_points == 100
    assert work_item.assignee_id == assignee_id
    assert work_item.sprint_id == sprint_id
    assert work_item.parent_id == parent_id

@pytest.mark.parametrize("story_points", [0, 100])
def test_work_item_create_accepts_story_point_boundaries(story_points):
    work_item = WorkItemCreate(
        project_id=uuid.uuid4(),
        status_id=uuid.uuid4(),
        title="Boundary story points",
        story_points=story_points,
    )
    assert work_item.story_points == story_points

@pytest.mark.parametrize(
    "payload",
    [
        {"status_id": uuid.uuid4(), "title": "Valid title"},
        {"project_id": uuid.uuid4(), "title": "Valid title"},
        {"project_id": "not-a-uuid", "status_id": uuid.uuid4(), "title": "Valid title"},
        {"project_id": uuid.uuid4(), "status_id": "not-a-uuid", "title": "Valid title"},
        {"project_id": uuid.uuid4(), "status_id": uuid.uuid4(), "title": "AB"},
        {"project_id": uuid.uuid4(), "status_id": uuid.uuid4(), "title": "T" * 256},
        {"project_id": uuid.uuid4(), "status_id": uuid.uuid4(), "title": "Invalid points", "story_points": -1},
        {"project_id": uuid.uuid4(), "status_id": uuid.uuid4(), "title": "Invalid points", "story_points": 101},
        {"project_id": uuid.uuid4(), "status_id": uuid.uuid4(), "title": "Invalid points", "story_points": 3.5},
        {"project_id": uuid.uuid4(), "status_id": uuid.uuid4(), "title": "Invalid points", "story_points": "5"},
        {"project_id": uuid.uuid4(), "status_id": uuid.uuid4(), "title": "Invalid points", "story_points": True},
        {"project_id": uuid.uuid4(), "status_id": uuid.uuid4(), "title": "Invalid type", "item_type": "FEATURE"},
        {"project_id": uuid.uuid4(), "status_id": uuid.uuid4(), "title": "Invalid priority", "priority": "BLOCKER"},
    ],
)
def test_work_item_create_rejects_invalid_fields(payload):
    with pytest.raises(ValidationError):
        WorkItemCreate.model_validate(payload)

def test_work_item_update_allows_every_declared_field_to_be_omitted():
    update = WorkItemUpdate()
    assert update.model_fields_set == set()
    assert set(WorkItemUpdate.model_fields) == {
        "title", "description", "status_id", "item_type", "priority",
        "story_points", "assignee_id", "sprint_id", "parent_id",
    }

def test_work_item_update_accepts_valid_partial_fields():
    status_id = uuid.uuid4()
    update = WorkItemUpdate(
        title="Update work item",
        description=None,
        status_id=status_id,
        item_type=WorkItemType.BUG,
        priority=WorkItemPriority.URGENT,
        story_points=0,
        assignee_id=None,
        sprint_id=None,
        parent_id=None,
    )
    assert update.title == "Update work item"
    assert update.description is None
    assert update.status_id == status_id
    assert update.item_type is WorkItemType.BUG
    assert update.priority is WorkItemPriority.URGENT
    assert update.story_points == 0
    assert update.assignee_id is None
    assert update.sprint_id is None
    assert update.parent_id is None

@pytest.mark.parametrize("title", ["T" * 3, "T" * 255])
def test_work_item_update_accepts_title_boundaries(title):
    update = WorkItemUpdate(title=title)
    assert update.title == title

@pytest.mark.parametrize("story_points", [0, 100])
def test_work_item_update_accepts_story_point_boundaries(story_points):
    update = WorkItemUpdate(story_points=story_points)
    assert update.story_points == story_points

@pytest.mark.parametrize(
    "payload",
    [
        {"title": "AB"},
        {"title": "T" * 256},
        {"title": None},
        {"status_id": "not-a-uuid"},
        {"status_id": None},
        {"story_points": -1},
        {"story_points": 101},
        {"story_points": 3.5},
        {"story_points": "5"},
        {"story_points": True},
        {"story_points": None},
        {"item_type": "FEATURE"},
        {"item_type": None},
        {"priority": "BLOCKER"},
        {"priority": None},
    ],
)
def test_work_item_update_rejects_invalid_provided_values(payload):
    with pytest.raises(ValidationError):
        WorkItemUpdate.model_validate(payload)

def test_work_item_response_serializes_orm_attributes():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    User.__table__.create(engine)
    Sprint.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)
    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(email="reporter@example.com", password_hash="reporter-hash", full_name="Reporter")
        assignee = User(email="assignee@example.com", password_hash="assignee-hash", full_name="Assignee")
        session.add_all([project, reporter, assignee])
        session.flush()
        status = WorkflowState(project_id=project.id, name="In Progress")
        sprint = Sprint(project_id=project.id, name="Sprint One")
        session.add_all([status, sprint])
        session.flush()
        parent = WorkItem(project_id=project.id, ticket_key="EXAMPLE-1", title="Parent work item", status_id=status.id, reporter_id=reporter.id)
        session.add(parent)
        session.flush()
        work_item = WorkItem(
            project_id=project.id, ticket_key="EXAMPLE-2", title="Implement response schema",
            description="Serialize persisted work-item fields", story_points=5,
            status_id=status.id, reporter_id=reporter.id, assignee_id=assignee.id,
            sprint_id=sprint.id, parent_id=parent.id,
            item_type=WorkItemType.TASK, priority=WorkItemPriority.HIGH,
        )
        session.add(work_item)
        session.commit()
        response = WorkItemResponse.model_validate(work_item)
        assert isinstance(response.id, uuid.UUID)
        assert response.project_id == project.id
        assert response.ticket_key == "EXAMPLE-2"
        assert response.title == "Implement response schema"
        assert response.description == "Serialize persisted work-item fields"
        assert response.item_type is WorkItemType.TASK
        assert response.priority is WorkItemPriority.HIGH
        assert response.story_points == 5
        assert response.status_id == status.id
        assert response.assignee_id == assignee.id
        assert response.reporter_id == reporter.id
        assert response.sprint_id == sprint.id
        assert response.parent_id == parent.id
        assert isinstance(response.created_at, datetime)
        assert isinstance(response.updated_at, datetime)
    assert set(WorkItemResponse.model_fields) == {
        "id", "project_id", "ticket_key", "title", "description", "item_type",
        "priority", "story_points", "status_id", "assignee_id", "reporter_id",
        "sprint_id", "parent_id", "created_at", "updated_at",
    }
    engine.dispose()

def test_work_item_detail_response_serializes_related_records_and_defaults():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    User.__table__.create(engine)
    Sprint.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)
    Comment.__table__.create(engine)
    Attachment.__table__.create(engine)
    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(email="reporter@example.com", password_hash="reporter-hash", full_name="Reporter")
        session.add_all([project, reporter])
        session.flush()
        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()
        work_item = WorkItem(project_id=project.id, ticket_key="EXAMPLE-1", title="Work item detail", status_id=status.id, reporter_id=reporter.id)
        session.add(work_item)
        session.flush()
        comment = Comment(work_item_id=work_item.id, author_id=reporter.id, body="A persisted comment")
        attachment = Attachment(work_item_id=work_item.id, uploaded_by_id=reporter.id, file_name="design.pdf", s3_url="s3://example/design.pdf", file_size_bytes=2048, mime_type="application/pdf")
        session.add_all([comment, attachment])
        session.commit()
        detail = WorkItemDetailResponse.model_validate(work_item)
        assert detail.assignee is None
        assert isinstance(detail.reporter, UserResponse)
        assert detail.reporter.id == reporter.id
        assert len(detail.comments) == 1
        assert detail.comments[0].id == comment.id
        assert detail.comments[0].body == "A persisted comment"
        assert isinstance(detail.comments[0].author, UserResponse)
        assert detail.comments[0].author.id == reporter.id
        assert isinstance(detail.comments[0].created_at, datetime)
        assert len(detail.attachments) == 1
        assert detail.attachments[0].id == attachment.id
        assert detail.attachments[0].file_name == "design.pdf"
        assert detail.attachments[0].s3_url == "s3://example/design.pdf"
        assert detail.attachments[0].file_size_bytes == 2048
        assert detail.attachments[0].mime_type == "application/pdf"
        assert isinstance(detail.attachments[0].uploaded_at, datetime)
        serialized = detail.model_dump()
        assert set(serialized) == set(WorkItemResponse.model_fields) | {"assignee", "reporter", "comments", "attachments"}
        assert set(serialized["comments"][0]) == {"id", "body", "author", "created_at"}
        assert set(serialized["attachments"][0]) == {"id", "file_name", "s3_url", "file_size_bytes", "mime_type", "uploaded_at"}
        assert "password_hash" not in serialized["reporter"]
        assert "password_hash" not in serialized["comments"][0]["author"]
        empty_work_item = WorkItem(project_id=project.id, ticket_key="EXAMPLE-2", title="Work item without details", status_id=status.id, reporter_id=reporter.id)
        session.add(empty_work_item)
        session.commit()
        empty_detail = WorkItemDetailResponse.model_validate(empty_work_item)
        assert empty_detail.comments == []
        assert empty_detail.attachments == []
        empty_payload = WorkItemResponse.model_validate(empty_work_item).model_dump()
        empty_payload["reporter"] = UserResponse.model_validate(reporter)
        empty_payload["assignee"] = None
        detail_with_omitted_collections = WorkItemDetailResponse.model_validate(empty_payload)
        assert detail_with_omitted_collections.comments == []
        assert detail_with_omitted_collections.attachments == []
    engine.dispose()

# --- Extra checks from incoming (10) ---

def _create_payload(**overrides):
    payload = {"project_id": uuid.UUID(int=1), "status_id": uuid.UUID(int=2), "title": "Build feature"}
    return {**payload, **overrides}

@pytest.mark.parametrize("item_type", list(WorkItemType))
def test_work_item_create_accepts_supported_item_types_extra(item_type):
    work_item = WorkItemCreate.model_validate(_create_payload(item_type=item_type.value))
    assert work_item.item_type is item_type

@pytest.mark.parametrize("priority", list(WorkItemPriority))
def test_work_item_create_accepts_supported_priorities_extra(priority):
    work_item = WorkItemCreate.model_validate(_create_payload(priority=priority.value))
    assert work_item.priority is priority

@pytest.mark.parametrize(("field", "value"), [("item_type", "FEATURE"), ("priority", "BLOCKER")])
def test_work_item_create_rejects_unsupported_enum_values_extra(field, value):
    with pytest.raises(ValidationError):
        WorkItemCreate.model_validate(_create_payload(**{field: value}))

@pytest.mark.parametrize("story_points", ["5", True])
def test_work_item_create_rejects_non_integer_story_points_extra(story_points):
    with pytest.raises(ValidationError):
        WorkItemCreate.model_validate(_create_payload(story_points=story_points))

@pytest.mark.parametrize("title", [None, "ab", "T" * 256])
def test_work_item_update_rejects_invalid_provided_title_extra(title):
    with pytest.raises(ValidationError):
        WorkItemUpdate.model_validate({"title": title})

@pytest.mark.parametrize(("field", "enum_type"), [("item_type", WorkItemType), ("priority", WorkItemPriority)])
def test_work_item_update_accepts_supported_enum_values_extra(field, enum_type):
    for enum_value in enum_type:
        update = WorkItemUpdate.model_validate({field: enum_value.value})
        assert getattr(update, field) is enum_value

@pytest.mark.parametrize(("field", "value"), [("item_type", "FEATURE"), ("priority", "BLOCKER")])
def test_work_item_update_rejects_unsupported_enum_values_extra(field, value):
    with pytest.raises(ValidationError):
        WorkItemUpdate.model_validate({field: value})

@pytest.mark.parametrize("field", ["title", "status_id", "item_type", "priority", "story_points"])
def test_work_item_update_rejects_null_for_non_nullable_fields_extra(field):
    with pytest.raises(ValidationError):
        WorkItemUpdate.model_validate({field: None})

@pytest.mark.parametrize("field", ["description", "assignee_id", "sprint_id", "parent_id"])
def test_work_item_update_allows_null_for_nullable_fields_extra(field):
    update = WorkItemUpdate.model_validate({field: None})
    assert field in update.model_fields_set
    assert getattr(update, field) is None

@pytest.mark.parametrize("story_points", ["5", True])
def test_work_item_update_rejects_non_integer_story_points_extra(story_points):
    with pytest.raises(ValidationError):
        WorkItemUpdate.model_validate({"story_points": story_points})