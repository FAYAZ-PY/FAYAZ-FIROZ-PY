from typing import Optional

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    key: str = Field(..., min_length=2, max_length=10, pattern=r"^[A-Z]+$")
    description: Optional[str] = None


class ProjectResponse(BaseModel):
    id: uuid.UUID
    name: str
    key: str
    description: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
