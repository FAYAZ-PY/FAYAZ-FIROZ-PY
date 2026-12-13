import uuid

import pytest
from pydantic import ValidationError

from app.models.enums import WorkItemPriority, WorkItemType
from app.schemas.work_item import WorkItemCreate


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
        {
            "project_id": uuid.uuid4(),
            "status_id": uuid.uuid4(),
            "title": "Invalid points",
            "story_points": -1,
        },
        {
            "project_id": uuid.uuid4(),
            "status_id": uuid.uuid4(),
            "title": "Invalid points",
            "story_points": 101,
        },
        {
            "project_id": uuid.uuid4(),
            "status_id": uuid.uuid4(),
            "title": "Invalid points",
            "story_points": 3.5,
        },
        {
            "project_id": uuid.uuid4(),
            "status_id": uuid.uuid4(),
            "title": "Invalid points",
            "story_points": "5",
        },
        {
            "project_id": uuid.uuid4(),
            "status_id": uuid.uuid4(),
            "title": "Invalid points",
            "story_points": True,
        },
        {
            "project_id": uuid.uuid4(),
            "status_id": uuid.uuid4(),
            "title": "Invalid type",
            "item_type": "FEATURE",
        },
        {
            "project_id": uuid.uuid4(),
            "status_id": uuid.uuid4(),
            "title": "Invalid priority",
            "priority": "BLOCKER",
        },
    ],
)
def test_work_item_create_rejects_invalid_fields(payload):
    with pytest.raises(ValidationError):
        WorkItemCreate.model_validate(payload)
