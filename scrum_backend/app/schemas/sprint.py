import uuid
from datetime import datetime
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.models.enums import SprintStatus


class SprintCreate(BaseModel):
    project_id: uuid.UUID
    name: str = Field(..., min_length=2, max_length=100)
    goal: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

    @model_validator(mode="after")
    def validate_date_order(self) -> "SprintCreate":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date <= self.start_date
        ):
            raise ValueError("end_date must be later than start_date")
        return self


class SprintUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    goal: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: Optional[SprintStatus] = None

    @field_validator("name", "status", mode="before")
    @classmethod
    def reject_null_when_provided(cls, value: object) -> object:
        if value is None:
            raise ValueError("This field cannot be null when provided")
        return value


class SprintResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    goal: Optional[str]
    start_date: Optional[datetime]
    end_date: Optional[datetime]
    status: SprintStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
