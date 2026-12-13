import pytest
from pydantic import ValidationError

from app.schemas.project import ProjectCreate


def test_project_create_accepts_valid_values_and_optional_description():
    project = ProjectCreate(
        name="Project Alpha",
        key="PA",
        description="A project description",
    )
    project_without_description = ProjectCreate(name="Project Beta", key="PB")

    assert project.name == "Project Alpha"
    assert project.key == "PA"
    assert project.description == "A project description"
    assert project_without_description.description is None
    assert (
        ProjectCreate(name="Project Gamma", key="PG", description=None).description
        is None
    )


def test_project_create_accepts_name_and_key_boundaries():
    project = ProjectCreate(name="N" * 100, key="A" * 10)

    assert len(project.name) == 100
    assert len(project.key) == 10
    assert ProjectCreate(name="NN", key="AA").key == "AA"


@pytest.mark.parametrize(
    "payload",
    [
        {"key": "PA"},
        {"name": "Project Alpha"},
        {"name": "N", "key": "AA"},
        {"name": "N" * 101, "key": "AA"},
        {"name": "Project Alpha", "key": "A"},
        {"name": "Project Alpha", "key": "A" * 11},
        {"name": "Project Alpha", "key": "pa"},
        {"name": "Project Alpha", "key": "P1"},
        {"name": "Project Alpha", "key": "P-"},
    ],
)
def test_project_create_rejects_invalid_name_or_key(payload):
    with pytest.raises(ValidationError):
        ProjectCreate.model_validate(payload)
