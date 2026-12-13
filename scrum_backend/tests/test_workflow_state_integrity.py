import uuid

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.models.project import Project
from app.models.sprint import WorkflowState
from app.models.user import User
from app.models.work_item import WorkItem
from app.schemas.work_item import WorkItemUpdate
from app.services.work_item_service import (
    CrossProjectWorkflowStateError,
    update_work_item,
)


@pytest.fixture
def workflow_state_update_context():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        other_project = Project(name="Other Project", key="OTHER")
        reporter = User(
            email="reporter@example.com",
            password_hash="hashed-password",
            full_name="Reporter",
        )
        session.add_all([project, other_project, reporter])
        session.flush()

        current_status = WorkflowState(project_id=project.id, name="To Do")
        same_project_status = WorkflowState(
            project_id=project.id,
            name="In Progress",
        )
        other_project_status = WorkflowState(
            project_id=other_project.id,
            name="Other To Do",
        )
        session.add_all(
            [current_status, same_project_status, other_project_status]
        )
        session.flush()

        work_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Work item",
            status_id=current_status.id,
            reporter_id=reporter.id,
        )
        session.add(work_item)
        session.commit()

        yield (
            session,
            work_item,
            current_status,
            same_project_status,
            other_project_status,
        )

    engine.dispose()


def create_update_client(session):
    test_app = FastAPI()

    @test_app.exception_handler(CrossProjectWorkflowStateError)
    async def handle_cross_project_status(
        request: Request,
        error: CrossProjectWorkflowStateError,
    ) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(error)})

    @test_app.patch("/api/v1/work-items/{work_item_id}")
    def update_work_item_request(
        work_item_id: uuid.UUID,
        update_data: WorkItemUpdate,
    ):
        work_item = update_work_item(session, work_item_id, update_data)
        return {"status_id": str(work_item.status_id)}

    return TestClient(test_app)


def test_work_item_rejects_status_from_another_project_with_http_400(
    workflow_state_update_context,
):
    session, work_item, current_status, _, other_project_status = (
        workflow_state_update_context
    )
    client = create_update_client(session)

    with client:
        response = client.patch(
            f"/api/v1/work-items/{work_item.id}",
            json={"status_id": str(other_project_status.id)},
        )

    assert response.status_code == 400
    session.refresh(work_item)
    assert work_item.status_id == current_status.id


def test_work_item_accepts_status_from_the_same_project(
    workflow_state_update_context,
):
    session, work_item, _, same_project_status, _ = (
        workflow_state_update_context
    )
    client = create_update_client(session)

    with client:
        response = client.patch(
            f"/api/v1/work-items/{work_item.id}",
            json={"status_id": str(same_project_status.id)},
        )

    assert response.status_code == 200
    assert response.json()["status_id"] == str(same_project_status.id)
