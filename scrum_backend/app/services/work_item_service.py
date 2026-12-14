import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.sprint import WorkflowState
from app.models.work_item import WorkItem
from app.schemas.work_item import WorkItemCreate, WorkItemUpdate


class CrossProjectWorkflowStateError(ValueError):
    def __init__(self) -> None:
        super().__init__("A work item must use a workflow state from its project")


class DuplicateTicketKeyError(Exception):
    def __init__(self, ticket_key: str) -> None:
        self.ticket_key = ticket_key
        super().__init__(f"Ticket key {ticket_key} already exists")


class SelfParentError(ValueError):
    def __init__(self) -> None:
        super().__init__("A work item cannot be its own parent")


def _is_ticket_key_conflict(error: IntegrityError) -> bool:
    diagnostic = getattr(error.orig, "diag", None)
    constraint_name = getattr(diagnostic, "constraint_name", None)
    if constraint_name == "ix_work_items_ticket_key":
        return True

    message = str(error.orig)
    return (
        "UNIQUE constraint failed:" in message
        and "work_items.ticket_key" in message
    )


def create_work_item(
    session: Session,
    work_item_data: WorkItemCreate,
    *,
    reporter_id: uuid.UUID,
) -> WorkItem:
    project = session.scalar(
        select(Project)
        .where(Project.id == work_item_data.project_id)
        .with_for_update()
    )
    if project is None:
        raise LookupError(f"Project {work_item_data.project_id} does not exist")

    prefix = f"{project.key}-"
    ticket_keys = session.scalars(
        select(WorkItem.ticket_key).where(WorkItem.project_id == project.id)
    )
    existing_numbers = (
        int(ticket_key[len(prefix) :])
        for ticket_key in ticket_keys
        if ticket_key.startswith(prefix)
        and ticket_key[len(prefix) :].isdecimal()
    )
    next_number = max(existing_numbers, default=0) + 1

    work_item = WorkItem(
        **work_item_data.model_dump(),
        ticket_key=f"{prefix}{next_number}",
        reporter_id=reporter_id,
    )
    session.add(work_item)
    try:
        session.flush()
    except IntegrityError as error:
        is_duplicate_ticket_key = _is_ticket_key_conflict(error)
        session.rollback()
        if is_duplicate_ticket_key:
            raise DuplicateTicketKeyError(work_item.ticket_key) from error
        raise
    return work_item


def update_work_item(
    session: Session,
    work_item_id: uuid.UUID,
    update_data: WorkItemUpdate,
) -> WorkItem:
    work_item = session.get(WorkItem, work_item_id)
    if work_item is None:
        raise LookupError(f"Work item {work_item_id} does not exist")

    update_fields = update_data.model_dump(exclude_unset=True)
    if update_fields.get("parent_id") == work_item.id:
        raise SelfParentError()

    status_id = update_fields.get("status_id")
    if status_id is not None:
        status_project_id = session.scalar(
            select(WorkflowState.project_id).where(WorkflowState.id == status_id)
        )
        if status_project_id != work_item.project_id:
            raise CrossProjectWorkflowStateError()

    for field, value in update_fields.items():
        setattr(work_item, field, value)

    session.flush()
    return work_item
