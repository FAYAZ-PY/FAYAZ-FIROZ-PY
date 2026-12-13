import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.models.project import Project
from app.models.sprint import WorkflowState
from app.models.user import User
from app.models.work_item import WorkItem
from app.schemas.work_item import WorkItemCreate
from app.services.work_item_service import (
    DuplicateTicketKeyError,
    create_work_item,
)


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as db_session:
        yield db_session

    engine.dispose()


def create_project_with_reporter_and_status(session, key):
    project = Project(name=f"{key} project", key=key)
    reporter = User(
        email=f"{key.lower()}@example.com",
        password_hash="hashed-password",
        full_name="Reporter",
    )
    session.add_all([project, reporter])
    session.flush()

    status = WorkflowState(project_id=project.id, name="To Do")
    session.add(status)
    session.flush()

    return project, reporter, status


def create_work_item_request(project, status):
    return WorkItemCreate(
        project_id=project.id,
        status_id=status.id,
        title="Example work item",
    )


def test_new_project_work_item_receives_first_ticket_key(session):
    project, reporter, status = create_project_with_reporter_and_status(
        session, "PROJ"
    )

    work_item = create_work_item(
        session,
        create_work_item_request(project, status),
        reporter_id=reporter.id,
    )

    assert work_item.ticket_key == "PROJ-1"
    assert work_item.project_id == project.id


def test_new_work_item_increments_existing_project_ticket_key(session):
    project, reporter, status = create_project_with_reporter_and_status(
        session, "PROJ"
    )
    first_item = create_work_item(
        session,
        create_work_item_request(project, status),
        reporter_id=reporter.id,
    )
    session.flush()

    second_item = create_work_item(
        session,
        create_work_item_request(project, status),
        reporter_id=reporter.id,
    )

    assert first_item.ticket_key == "PROJ-1"
    assert second_item.ticket_key == "PROJ-2"


def test_ticket_numbering_is_scoped_to_each_project(session):
    first_project, reporter, first_status = create_project_with_reporter_and_status(
        session, "PROJ"
    )
    second_project, _, second_status = create_project_with_reporter_and_status(
        session, "TEAM"
    )
    create_work_item(
        session,
        create_work_item_request(first_project, first_status),
        reporter_id=reporter.id,
    )

    second_item = create_work_item(
        session,
        create_work_item_request(second_project, second_status),
        reporter_id=reporter.id,
    )

    assert second_item.ticket_key == "TEAM-1"


def test_duplicate_ticket_key_is_rejected_with_http_409(session):
    project, reporter, status = create_project_with_reporter_and_status(
        session, "PROJ"
    )
    other_project, _, other_status = create_project_with_reporter_and_status(
        session, "OTHER"
    )
    session.add(
        WorkItem(
            project_id=other_project.id,
            ticket_key="PROJ-1",
            title="Existing conflicting key",
            status_id=other_status.id,
            reporter_id=reporter.id,
        )
    )
    session.commit()

    test_app = FastAPI()

    @test_app.exception_handler(DuplicateTicketKeyError)
    async def handle_duplicate_ticket_key(
        request: Request,
        error: DuplicateTicketKeyError,
    ) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(error)})

    @test_app.post("/api/v1/work-items")
    def create_work_item_request(work_item_data: WorkItemCreate):
        return create_work_item(
            session,
            work_item_data,
            reporter_id=reporter.id,
        )

    with TestClient(test_app) as client:
        response = client.post(
            "/api/v1/work-items",
            json={
                "project_id": str(project.id),
                "status_id": str(status.id),
                "title": "New work item",
            },
        )

    assert response.status_code == 409
    assert "PROJ-1" in response.json()["detail"]
    assert (
        session.scalar(
            select(WorkItem.id).where(WorkItem.project_id == project.id)
        )
        is None
    )
