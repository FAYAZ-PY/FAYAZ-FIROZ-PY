from datetime import timezone

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session

from app.models.enums import UserRole
from app.models.project import Project, ProjectMember
from app.models.user import User


def test_project_member_uses_composite_key_and_parent_foreign_keys():
    table = ProjectMember.__table__

    assert {column.name for column in table.primary_key.columns} == {
        "project_id",
        "user_id",
    }
    assert {
        foreign_key.target_fullname
        for column in table.columns
        for foreign_key in column.foreign_keys
    } == {"projects.id", "users.id"}


def test_project_member_defaults_role_and_joined_at():
    engine = create_engine("sqlite:///:memory:")
    Project.__table__.create(engine)
    User.__table__.create(engine)
    ProjectMember.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        user = User(
            email="member@example.com",
            password_hash="hash",
            full_name="Member",
        )
        session.add_all([project, user])
        session.flush()

        membership = ProjectMember(project_id=project.id, user_id=user.id)
        session.add(membership)
        session.commit()

        assert membership.member_role is UserRole.DEVELOPER
        assert membership.joined_at is not None

    joined_at = ProjectMember.__table__.c.joined_at
    assert joined_at.type.timezone is True
    assert joined_at.default.arg(None).tzinfo is timezone.utc

    engine.dispose()


@pytest.mark.parametrize("delete_parent", ["project", "user"])
def test_project_member_cascades_when_parent_is_deleted(delete_parent):
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Project.__table__.create(engine)
    User.__table__.create(engine)
    ProjectMember.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        user = User(
            email="member@example.com",
            password_hash="hash",
            full_name="Member",
        )
        session.add_all([project, user])
        session.flush()

        membership = ProjectMember(project_id=project.id, user_id=user.id)
        session.add(membership)
        session.commit()

        if delete_parent == "project":
            session.delete(project)
        else:
            session.delete(user)
        session.commit()

        assert (
            session.scalar(
                select(ProjectMember.project_id).where(
                    ProjectMember.project_id == project.id,
                    ProjectMember.user_id == user.id,
                )
            )
            is None
        )

    engine.dispose()
