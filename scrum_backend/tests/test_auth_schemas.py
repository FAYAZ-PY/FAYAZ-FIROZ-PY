import pytest
from pydantic import ValidationError

from app.models.enums import UserRole
from app.schemas.auth import UserCreate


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
