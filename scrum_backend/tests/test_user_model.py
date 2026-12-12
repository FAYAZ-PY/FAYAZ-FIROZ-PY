import uuid
from datetime import timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import UserRole
from app.models.user import User


def test_new_user_receives_uuid_timestamps_and_defaults():
    engine = create_engine("sqlite:///:memory:")
    User.__table__.create(engine)

    with Session(engine) as session:
        user = User()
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
