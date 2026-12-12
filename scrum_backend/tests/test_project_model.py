import uuid
from datetime import timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.project import Project


def test_project_persists_with_uuid_timestamp_and_documented_fields():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        session.add(project)
        session.commit()

        assert isinstance(project.id, uuid.UUID)
        assert project.created_at is not None
        assert project.name == "Example Project"
        assert project.key == "EXAMPLE"
        assert project.description is None

    columns = Project.__table__.c
    assert columns.name.nullable is False
    assert columns.name.type.length == 100
    assert columns.key.nullable is False
    assert columns.key.type.length == 10
    assert columns.key.unique is True
    assert columns.key.index is True
    assert columns.description.nullable is True
    assert columns.created_at.type.timezone is True
    assert columns.created_at.default.arg(None).tzinfo is timezone.utc

    engine.dispose()


def test_project_key_must_be_unique():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)

    with Session(engine) as session:
        session.add(Project(name="First Project", key="EXAMPLE"))
        session.commit()

        session.add(Project(name="Second Project", key="EXAMPLE"))
        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()
