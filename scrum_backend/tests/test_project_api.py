import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.schemas.project import ProjectCreate


@pytest.fixture
def client():
    test_app = FastAPI()

    @test_app.post("/api/v1/projects")
    def validate_project_request(project_data: ProjectCreate):
        return {"key": project_data.key}

    with TestClient(test_app) as test_client:
        yield test_client


@pytest.mark.parametrize("key", ["A", "A" * 11, "ab", "A1", "A-"])
def test_project_create_rejects_invalid_key_with_http_422(client, key):
    response = client.post(
        "/api/v1/projects",
        json={"name": "Example Project", "key": key},
    )

    assert response.status_code == 422


def test_project_create_request_accepts_a_valid_key(client):
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "Example Project",
            "key": "EX",
            "description": "A valid project",
        },
    )

    assert response.status_code == 200
    assert response.json()["key"] == "EX"
