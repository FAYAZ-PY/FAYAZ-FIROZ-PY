import uuid

import pytest
from pydantic import ValidationError

from app.models.enums import WorkItemPriority, WorkItemType
from app.schemas.work_item import WorkItemCreate, WorkItemUpdate


def create_payload(**overrides):
    payload = {
        "project_id": uuid.UUID(int=1),
        "status_id": uuid.UUID(int=2),
        "title": "Build feature",
    }
    return {**payload, **overrides}


@pytest.mark.parametrize("title", ["abc", "T" * 255])
def test_work_item_create_accepts_title_boundaries_and_defaults(title):
    work_item = WorkItemCreate.model_validate(create_payload(title=title))

    assert work_item.title == title
    assert work_item.item_type is WorkItemType.STORY
    assert work_item.priority is WorkItemPriority.MEDIUM
    assert work_item.story_points is None


@pytest.mark.parametrize("title", ["ab", "T" * 256])
def test_work_item_create_rejects_title_outside_supported_length(title):
    with pytest.raises(ValidationError):
        WorkItemCreate.model_validate(create_payload(title=title))


@pytest.mark.parametrize("item_type", list(WorkItemType))
def test_work_item_create_accepts_supported_item_types(item_type):
    work_item = WorkItemCreate.model_validate(
        create_payload(item_type=item_type.value)
    )

    assert work_item.item_type is item_type


@pytest.mark.parametrize("priority", list(WorkItemPriority))
def test_work_item_create_accepts_supported_priorities(priority):
    work_item = WorkItemCreate.model_validate(
        create_payload(priority=priority.value)
    )

    assert work_item.priority is priority


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("item_type", "FEATURE"),
        ("priority", "BLOCKER"),
    ],
)
def test_work_item_create_rejects_unsupported_enum_values(field, value):
    with pytest.raises(ValidationError):
        WorkItemCreate.model_validate(create_payload(**{field: value}))


@pytest.mark.parametrize("story_points", ["5", True])
def test_work_item_create_rejects_non_integer_story_points(story_points):
    with pytest.raises(ValidationError):
        WorkItemCreate.model_validate(create_payload(story_points=story_points))


def test_work_item_update_allows_omitted_fields():
    update = WorkItemUpdate.model_validate({})

    assert update.model_fields_set == set()


@pytest.mark.parametrize("title", ["abc", "T" * 255])
def test_work_item_update_accepts_title_boundaries(title):
    update = WorkItemUpdate.model_validate({"title": title})

    assert update.title == title


@pytest.mark.parametrize("title", [None, "ab", "T" * 256])
def test_work_item_update_rejects_invalid_provided_title(title):
    with pytest.raises(ValidationError):
        WorkItemUpdate.model_validate({"title": title})


@pytest.mark.parametrize(
    ("field", "enum_type"),
    [
        ("item_type", WorkItemType),
        ("priority", WorkItemPriority),
    ],
)
def test_work_item_update_accepts_supported_enum_values(field, enum_type):
    for enum_value in enum_type:
        update = WorkItemUpdate.model_validate({field: enum_value.value})

        assert getattr(update, field) is enum_value


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("item_type", "FEATURE"),
        ("priority", "BLOCKER"),
    ],
)
def test_work_item_update_rejects_unsupported_enum_values(field, value):
    with pytest.raises(ValidationError):
        WorkItemUpdate.model_validate({field: value})


@pytest.mark.parametrize(
    "field",
    ["title", "status_id", "item_type", "priority", "story_points"],
)
def test_work_item_update_rejects_null_for_non_nullable_fields(field):
    with pytest.raises(ValidationError):
        WorkItemUpdate.model_validate({field: None})


@pytest.mark.parametrize(
    "field",
    ["description", "assignee_id", "sprint_id", "parent_id"],
)
def test_work_item_update_allows_null_for_nullable_fields(field):
    update = WorkItemUpdate.model_validate({field: None})

    assert field in update.model_fields_set
    assert getattr(update, field) is None


@pytest.mark.parametrize("story_points", ["5", True])
def test_work_item_update_rejects_non_integer_story_points(story_points):
    with pytest.raises(ValidationError):
        WorkItemUpdate.model_validate({"story_points": story_points})
