import pytest

from app.models.enums import (
    SprintStatus,
    StateCategory,
    UserRole,
    WorkItemPriority,
    WorkItemType,
)


@pytest.mark.parametrize(
    ("enum_type", "expected_values"),
    [
        (
            UserRole,
            {
                "ADMIN": "ADMIN",
                "PRODUCT_OWNER": "PRODUCT_OWNER",
                "SCRUM_MASTER": "SCRUM_MASTER",
                "DEVELOPER": "DEVELOPER",
            },
        ),
        (
            WorkItemType,
            {
                "EPIC": "EPIC",
                "STORY": "STORY",
                "TASK": "TASK",
                "BUG": "BUG",
            },
        ),
        (
            WorkItemPriority,
            {
                "LOW": "LOW",
                "MEDIUM": "MEDIUM",
                "HIGH": "HIGH",
                "URGENT": "URGENT",
            },
        ),
        (
            SprintStatus,
            {
                "PLANNED": "PLANNED",
                "ACTIVE": "ACTIVE",
                "COMPLETED": "COMPLETED",
            },
        ),
        (
            StateCategory,
            {
                "TO_DO": "TO_DO",
                "IN_PROGRESS": "IN_PROGRESS",
                "DONE": "DONE",
            },
        ),
    ],
)
def test_domain_enums_expose_supported_string_values(enum_type, expected_values):
    actual_values = {member.name: member.value for member in enum_type}

    assert actual_values == expected_values
    assert all(isinstance(value, str) for value in actual_values.values())
