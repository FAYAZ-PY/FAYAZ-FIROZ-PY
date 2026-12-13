import uuid

import pytest
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from app.schemas.sprint import SprintCreate


@pytest.fixture
def sprint_create_client():
    test_app = FastAPI()

    @test_app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(
        request: Request,
        error: RequestValidationError,
    ) -> JSONResponse:
        errors = error.errors()
        date_range_error = any(
            item["msg"].endswith("end_date must be later than start_date")
            for item in errors
        )
        status_code = 400 if date_range_error else 422
        return JSONResponse(
            status_code=status_code,
            content={"detail": [item["msg"] for item in errors]},
        )

    @test_app.post("/api/v1/sprints")
    def create_sprint(sprint: SprintCreate):
        return {"name": sprint.name}

    return TestClient(test_app)


@pytest.mark.parametrize(
    ("start_date", "end_date"),
    [
        ("2026-01-02T00:00:00", "2026-01-01T00:00:00"),
        ("2026-01-01T00:00:00", "2026-01-01T00:00:00"),
    ],
)
def test_sprint_create_rejects_end_date_not_later_than_start_date(
    sprint_create_client,
    start_date,
    end_date,
):
    response = sprint_create_client.post(
        "/api/v1/sprints",
        json={
            "project_id": str(uuid.uuid4()),
            "name": "Sprint One",
            "start_date": start_date,
            "end_date": end_date,
        },
    )

    assert response.status_code == 400
    assert "end_date must be later than start_date" in str(response.json())
