from __future__ import annotations

import uuid
from enum import Enum
from typing import List, TYPE_CHECKING

from sqlalchemy import Enum as SQLEnum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.work_item import WorkItem

class WorkflowCategory(str, Enum):
    TO_DO = "TO_DO"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"

class WorkflowState(Base):
    __tablename__ = "workflow_states"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    category: Mapped[WorkflowCategory] = mapped_column(
        SQLEnum(WorkflowCategory), nullable=False, default=WorkflowCategory.TO_DO
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    work_items: Mapped[List["WorkItem"]] = relationship(
        "WorkItem", back_populates="status_state"
    )