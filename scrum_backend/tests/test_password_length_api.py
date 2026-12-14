import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.schemas.auth import UserCreate


@pytest.fixture
def client():
    test_app = FastAPI()

    @test_app.post("/api/v1/users")
    def validate_user_create_request(user: UserCreate):
        return {"email": str(user.email), "password_length": len(user.password)}

    with TestClient(test_app) as test_client:
        yield test_client


@pytest.mark.parametrize("password_length", [7, 65])
def test_user_create_request_rejects_password_outside_supported_length(
    client,
    password_length,
):
    response = client.post(
        "/api/v1/users",
        json={
            "email": "developer@example.com",
            "full_name": "Developer",
            "password": "P" * password_length,
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize("password_length", [8, 64])
def test_user_create_request_accepts_password_boundary_lengths(
    client,
    password_length,
):
    response = client.post(
        "/api/v1/users",
        json={
            "email": "developer@example.com",
            "full_name": "Developer",
            "password": "P" * password_length,
        },
    )

    assert response.status_code == 200
    assert response.json()["password_length"] == password_length
