import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import WorkItemPriority, WorkItemType
from app.schemas.auth import UserResponse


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


class WorkItemResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    ticket_key: str
    title: str
    description: Optional[str]
    item_type: WorkItemType
    priority: WorkItemPriority
    story_points: Optional[int]
    status_id: uuid.UUID
    assignee_id: Optional[uuid.UUID]
    reporter_id: uuid.UUID
    sprint_id: Optional[uuid.UUID]
    parent_id: Optional[uuid.UUID]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommentResponse(BaseModel):
    id: uuid.UUID
    body: str
    author: UserResponse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AttachmentResponse(BaseModel):
    id: uuid.UUID
    file_name: str
    s3_url: str
    file_size_bytes: int
    mime_type: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WorkItemDetailResponse(WorkItemResponse):
    assignee: Optional[UserResponse] = None
    reporter: UserResponse
    comments: List[CommentResponse] = Field(default_factory=list)
    attachments: List[AttachmentResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
