import uuid
from datetime import datetime

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import LoginRequest, UserCreate, UserResponse


def test_user_create_accepts_valid_email_and_defaults_role():
    user = UserCreate(
        email="developer@example.com",
        full_name="Developer",
        password="secure-pass",
    )

    assert str(user.email) == "developer@example.com"
    assert user.full_name == "Developer"
    assert user.password == "secure-pass"
    assert user.role is UserRole.DEVELOPER


@pytest.mark.parametrize(
    "payload",
    [
        {
            "email": "not-an-email",
            "full_name": "Developer",
            "password": "secure-pass",
        },
        {
            "email": "developer@example.com",
            "full_name": "A",
            "password": "secure-pass",
        },
        {
            "email": "developer@example.com",
            "full_name": "D" * 101,
            "password": "secure-pass",
        },
        {
            "email": "developer@example.com",
            "full_name": "Developer",
            "password": "short",
        },
        {
            "email": "developer@example.com",
            "full_name": "Developer",
            "password": "P" * 65,
        },
        {
            "email": "developer@example.com",
            "full_name": "Developer",
            "password": "secure-pass",
            "role": "PROJECT_ADMIN",
        },
    ],
)
def test_user_create_rejects_invalid_fields(payload):
    with pytest.raises(ValidationError):
        UserCreate.model_validate(payload)


def test_user_create_accepts_boundary_lengths_and_supported_role():
    user = UserCreate(
        email="developer@example.com",
        full_name="D" * 100,
        password="P" * 64,
        role=UserRole.SCRUM_MASTER,
    )

    assert len(user.full_name) == 100
    assert len(user.password) == 64
    assert user.role is UserRole.SCRUM_MASTER


def test_user_response_serializes_orm_user_without_password_fields():
    engine = create_engine("sqlite:///:memory:")
    User.__table__.create(engine)

    with Session(engine) as session:
        user = User(
            email="developer@example.com",
            password_hash="stored-hash",
            full_name="Developer",
        )
        session.add(user)
        session.commit()

        response = UserResponse.model_validate(user)
        data = response.model_dump()

        assert isinstance(response.id, uuid.UUID)
        assert response.email == "developer@example.com"
        assert response.full_name == "Developer"
        assert response.role is UserRole.DEVELOPER
        assert response.is_active is True
        assert isinstance(response.created_at, datetime)
        assert "password" not in data
        assert "password_hash" not in data

    assert set(UserResponse.model_fields) == {
        "id",
        "email",
        "full_name",
        "role",
        "is_active",
        "created_at",
    }

    engine.dispose()


def test_login_request_accepts_valid_email_and_required_password():
    login = LoginRequest(email="developer@example.com", password="x")

    assert str(login.email) == "developer@example.com"
    assert login.password == "x"


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": "secure-pass"},
        {"email": "developer@example.com"},
        {"email": "developer@example.com", "password": ""},
    ],
)
def test_login_request_rejects_invalid_email_or_missing_password(payload):
    with pytest.raises(ValidationError):
        LoginRequest.model_validate(payload)
