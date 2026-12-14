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
    SelfParentError,
    update_work_item,
)


@pytest.fixture
def parent_update_context():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        reporter = User(
            email="reporter@example.com",
            password_hash="hashed-password",
            full_name="Reporter",
        )
        session.add_all([project, reporter])
        session.flush()

        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()

        work_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Work item",
            status_id=status.id,
            reporter_id=reporter.id,
        )
        session.add(work_item)
        session.commit()

        yield session, work_item

    engine.dispose()


def test_setting_work_item_as_its_own_parent_returns_http_400(
    parent_update_context,
):
    session, work_item = parent_update_context
    test_app = FastAPI()

    @test_app.exception_handler(SelfParentError)
    async def handle_self_parent_error(
        request: Request,
        error: SelfParentError,
    ) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(error)})

    @test_app.patch("/api/v1/work-items/{work_item_id}")
    def update_work_item_request(
        work_item_id: uuid.UUID,
        update_data: WorkItemUpdate,
    ):
        return update_work_item(session, work_item_id, update_data)

    with TestClient(test_app) as client:
        response = client.patch(
            f"/api/v1/work-items/{work_item.id}",
            json={"parent_id": str(work_item.id)},
        )

    assert response.status_code == 400
    assert "cannot be its own parent" in response.json()["detail"]
    session.refresh(work_item)
    assert work_item.parent_id is None
