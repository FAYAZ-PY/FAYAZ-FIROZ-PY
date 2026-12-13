import uuid
from datetime import datetime

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectResponse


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


def test_project_response_serializes_orm_project():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Project Alpha", key="PA", description=None)
        session.add(project)
        session.commit()

        response = ProjectResponse.model_validate(project)
        data = response.model_dump()

        assert isinstance(response.id, uuid.UUID)
        assert response.name == "Project Alpha"
        assert response.key == "PA"
        assert response.description is None
        assert isinstance(response.created_at, datetime)
        assert data["description"] is None

    assert set(ProjectResponse.model_fields) == {
        "id",
        "name",
        "key",
        "description",
        "created_at",
    }

    engine.dispose()
