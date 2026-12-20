from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

class EventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length = 255)
    payload: dict[str, Any]

class EventResponse(BaseModel):
    id: int
    event_type: str
    payload: dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes = True)
    