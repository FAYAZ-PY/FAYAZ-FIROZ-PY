import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.enums import UserRole
from app.models.user import User


def test_new_user_receives_uuid_timestamps_and_defaults():
    engine = create_engine("sqlite:///:memory:")
    User.__table__.create(engine)

    with Session(engine) as session:
        user = User(
            email="developer@example.com",
            password_hash="hash",
            full_name="Developer",
        )
        session.add(user)
        session.commit()

        assert isinstance(user.id, uuid.UUID)
        assert user.created_at is not None
        assert user.updated_at is not None
        assert user.is_active is True
        assert user.role is UserRole.DEVELOPER

    for field_name in ("created_at", "updated_at"):
        column = User.__table__.c[field_name]
        assert column.type.timezone is True
        assert column.default.arg(None).tzinfo is timezone.utc

    engine.dispose()


def test_user_identity_fields_are_required_and_have_documented_lengths():
    columns = User.__table__.c

    assert columns.email.nullable is False
    assert columns.email.type.length == 255
    assert columns.email.unique is True
    assert columns.email.index is True
    assert columns.password_hash.nullable is False
    assert columns.password_hash.type.length == 255
    assert columns.full_name.nullable is False
    assert columns.full_name.type.length == 100
    assert columns.role.nullable is False
    assert columns.is_active.nullable is False


def test_user_email_must_be_unique():
    engine = create_engine("sqlite:///:memory:")
    User.__table__.create(engine)

    with Session(engine) as session:
        session.add(
            User(
                email="developer@example.com",
                password_hash="hash",
                full_name="Developer",
            )
        )
        session.commit()

        session.add(
            User(
                email="developer@example.com",
                password_hash="another-hash",
                full_name="Another Developer",
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()

    engine.dispose()


def test_updated_at_refreshes_when_user_changes():
    engine = create_engine("sqlite:///:memory:")
    User.__table__.create(engine)
    old_updated_at = datetime(2000, 1, 1, tzinfo=timezone.utc)

    with Session(engine) as session:
        user = User(
            email="developer@example.com",
            password_hash="hash",
            full_name="Developer",
            updated_at=old_updated_at,
        )
        session.add(user)
        session.commit()
        assert user.updated_at.replace(tzinfo=timezone.utc) == old_updated_at

        user.full_name = "Updated Developer"
        session.commit()

        assert user.updated_at.replace(tzinfo=timezone.utc) > old_updated_at

    engine.dispose()
