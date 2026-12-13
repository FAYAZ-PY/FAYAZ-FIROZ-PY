import uuid
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from app.models.enums import WorkItemPriority, WorkItemType


class WorkItemCreate(BaseModel):
    project_id: uuid.UUID
    status_id: uuid.UUID
    title: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    item_type: WorkItemType = WorkItemType.STORY
    priority: WorkItemPriority = WorkItemPriority.MEDIUM
    story_points: Optional[int] = Field(default=None, strict=True, ge=0, le=100)
    assignee_id: Optional[uuid.UUID] = None
    sprint_id: Optional[uuid.UUID] = None
    parent_id: Optional[uuid.UUID] = None


class WorkItemUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=255)
    description: Optional[str] = None
    status_id: Optional[uuid.UUID] = None
    item_type: Optional[WorkItemType] = None
    priority: Optional[WorkItemPriority] = None
    story_points: Optional[int] = Field(default=None, strict=True, ge=0, le=100)
    assignee_id: Optional[uuid.UUID] = None
    sprint_id: Optional[uuid.UUID] = None
    parent_id: Optional[uuid.UUID] = None

    @field_validator(
        "title",
        "status_id",
        "item_type",
        "priority",
        "story_points",
        mode="before",
    )
    @classmethod
    def reject_null_when_provided(cls, value: object) -> object:
        if value is None:
            raise ValueError("This field cannot be null when provided")
        return value
