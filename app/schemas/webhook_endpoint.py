from datetime import datetime

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
)


class WebhookEndpointCreate(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=100,
    )

    url: AnyHttpUrl


class WebhookEndpointCreatedResponse(BaseModel):
    id: int
    name: str
    url: str
    is_active: bool
    signing_secret: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WebhookEndpointResponse(BaseModel):
    id: int
    name: str
    url: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)