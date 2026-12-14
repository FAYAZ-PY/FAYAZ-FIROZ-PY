import uuid
from datetime import datetime

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import SprintStatus
from app.models.project import Project
from app.models.sprint import Sprint
from app.schemas.sprint import SprintCreate, SprintResponse, SprintUpdate


def test_sprint_create_accepts_required_fields_and_nullable_values():
    project_id = uuid.uuid4()
    sprint = SprintCreate(project_id=project_id, name="Sprint One")
    sprint_with_nulls = SprintCreate(
        project_id=project_id,
        name="Sprint Nulls",
        goal=None,
        start_date=None,
        end_date=None,
    )

    assert sprint.project_id == project_id
    assert sprint.name == "Sprint One"
    assert sprint.goal is None
    assert sprint.start_date is None
    assert sprint.end_date is None
    assert sprint_with_nulls.goal is None
    assert sprint_with_nulls.start_date is None
    assert sprint_with_nulls.end_date is None

    sprint_with_dates = SprintCreate(
        project_id=project_id,
        name="Sprint Two",
        goal="Deliver the first increment",
        start_date=datetime(2026, 1, 1),
        end_date=datetime(2026, 1, 14),
    )
    assert sprint_with_dates.goal == "Deliver the first increment"
    assert sprint_with_dates.start_date == datetime(2026, 1, 1)
    assert sprint_with_dates.end_date == datetime(2026, 1, 14)


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "Sprint One"},
        {"project_id": uuid.uuid4()},
        {"project_id": "not-a-uuid", "name": "Sprint One"},
        {"project_id": uuid.uuid4(), "name": "A"},
        {"project_id": uuid.uuid4(), "name": "S" * 101},
    ],
)
def test_sprint_create_rejects_missing_or_invalid_required_values(payload):
    with pytest.raises(ValidationError):
        SprintCreate.model_validate(payload)


def test_sprint_update_allows_every_field_to_be_omitted():
    update = SprintUpdate()

    assert update.model_fields_set == set()


def test_sprint_update_accepts_optional_fields_and_status():
    update = SprintUpdate(
        name="Sprint Updated",
        goal=None,
        start_date=None,
        end_date=None,
        status="ACTIVE",
    )

    assert update.name == "Sprint Updated"
    assert update.goal is None
    assert update.start_date is None
    assert update.end_date is None
    assert update.status is SprintStatus.ACTIVE


@pytest.mark.parametrize("status", ["UNKNOWN", "active", None])
def test_sprint_update_rejects_invalid_status(status):
    with pytest.raises(ValidationError):
        SprintUpdate.model_validate({"status": status})


@pytest.mark.parametrize("name", [None, "A", "S" * 101])
def test_sprint_update_rejects_invalid_provided_name(name):
    with pytest.raises(ValidationError):
        SprintUpdate.model_validate({"name": name})


def test_sprint_response_serializes_orm_sprint():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    Sprint.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Project Alpha", key="PA")
        session.add(project)
        session.flush()

        sprint = Sprint(
            project_id=project.id,
            name="Sprint One",
            goal="Deliver the first increment",
            start_date=datetime(2026, 1, 1),
            end_date=datetime(2026, 1, 14),
            status=SprintStatus.ACTIVE,
        )
        session.add(sprint)
        session.commit()

        response = SprintResponse.model_validate(sprint)
        data = response.model_dump()

        assert isinstance(response.id, uuid.UUID)
        assert response.project_id == project.id
        assert response.name == "Sprint One"
        assert response.goal == "Deliver the first increment"
        assert response.start_date == datetime(2026, 1, 1)
        assert response.end_date == datetime(2026, 1, 14)
        assert response.status is SprintStatus.ACTIVE
        assert isinstance(response.created_at, datetime)
        assert set(data) == {
            "id",
            "project_id",
            "name",
            "goal",
            "start_date",
            "end_date",
            "status",
            "created_at",
        }

    engine.dispose()
