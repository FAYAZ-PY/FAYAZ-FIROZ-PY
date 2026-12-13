import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.schemas.work_item import WorkItemCreate, WorkItemUpdate


@pytest.fixture
def client():
    test_app = FastAPI()

    @test_app.post("/api/v1/work-items")
    def validate_create_request(work_item: WorkItemCreate):
        return {"story_points": work_item.story_points}

    @test_app.patch("/api/v1/work-items/{work_item_id}")
    def validate_update_request(
        work_item_id: uuid.UUID,
        work_item: WorkItemUpdate,
    ):
        return {"story_points": work_item.story_points}

    with TestClient(test_app) as test_client:
        yield test_client


@pytest.mark.parametrize("story_points", [-1, 101])
def test_create_request_rejects_out_of_range_story_points(client, story_points):
    response = client.post(
        "/api/v1/work-items",
        json={
            "project_id": str(uuid.uuid4()),
            "status_id": str(uuid.uuid4()),
            "title": "Estimate the work",
            "story_points": story_points,
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize("story_points", [-1, 101])
def test_update_request_rejects_out_of_range_story_points(client, story_points):
    response = client.patch(
        f"/api/v1/work-items/{uuid.uuid4()}",
        json={"story_points": story_points},
    )

    assert response.status_code == 422


@pytest.mark.parametrize("story_points", [0, 100])
def test_create_request_accepts_story_point_boundaries(client, story_points):
    response = client.post(
        "/api/v1/work-items",
        json={
            "project_id": str(uuid.uuid4()),
            "status_id": str(uuid.uuid4()),
            "title": "Estimate the work",
            "story_points": story_points,
        },
    )

    assert response.status_code == 200
    assert response.json()["story_points"] == story_points


@pytest.mark.parametrize("story_points", [0, 100])
def test_update_request_accepts_story_point_boundaries(client, story_points):
    response = client.patch(
        f"/api/v1/work-items/{uuid.uuid4()}",
        json={"story_points": story_points},
    )

    assert response.status_code == 200
    assert response.json()["story_points"] == story_points
