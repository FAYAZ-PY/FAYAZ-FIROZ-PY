import uuid
from typing import List, TYPE_CHECKING

from sqlalchemy import Enum as SQLEnum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import WorkflowCategory

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.work_item import WorkItem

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
        SQLEnum(WorkflowCategory), default=WorkflowCategory.TO_DO, nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="workflow_states")
    work_items: Mapped[List["WorkItem"]] = relationship(
        "WorkItem", back_populates="status_state"
    )