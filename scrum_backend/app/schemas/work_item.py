import uuid
from typing import Optional

from pydantic import BaseModel, Field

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
