import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import WorkItemPriority, WorkItemType


class WorkItem(Base):
    __tablename__ = "work_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ticket_key: Mapped[str] = mapped_column(
        String(20), unique=True, index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    story_points: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workflow_states.id"),
        nullable=False,
        index=True,
    )
    reporter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    assignee_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    sprint_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sprints.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work_items.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    item_type: Mapped[WorkItemType] = mapped_column(
        SQLEnum(WorkItemType), default=WorkItemType.STORY, nullable=False
    )
    priority: Mapped[WorkItemPriority] = mapped_column(
        SQLEnum(WorkItemPriority), default=WorkItemPriority.MEDIUM, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    parent: Mapped[Optional["WorkItem"]] = relationship(
        "WorkItem", remote_side=[id], back_populates="children"
    )
    children: Mapped[List["WorkItem"]] = relationship(
        "WorkItem",
        back_populates="parent",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    project: Mapped["Project"] = relationship("Project")
    sprint: Mapped[Optional["Sprint"]] = relationship("Sprint")
    status_state: Mapped["WorkflowState"] = relationship("WorkflowState")
    assignee: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[assignee_id]
    )
    reporter: Mapped["User"] = relationship("User", foreign_keys=[reporter_id])
    comments: Mapped[List["Comment"]] = relationship(
        "Comment",
        back_populates="work_item",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    attachments: Mapped[List["Attachment"]] = relationship(
        "Attachment",
        back_populates="work_item",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    __table_args__ = (
        Index("idx_workitem_project_sprint", "project_id", "sprint_id"),
        Index("idx_workitem_status_priority", "status_id", "priority"),
    )
