import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class SubscriptionCreate(BaseModel):
    target_url: str = Field(..., examples=["https://api.example.com/webhooks"])
    secret_key: str = Field(..., min_length=16, examples=["whsec_your_secret_key_here"])
    event_type: str = Field(..., examples=["payment.completed"])
    max_retries: int = Field(default=5, ge=1, le=10)
    timeout_seconds: int = Field(default=5, ge=1, le=30)


class SubscriptionResponse(BaseModel):
    id: uuid.UUID
    target_url: str
    event_type: str
    is_active: bool
    max_retries: int
    timeout_seconds: int
    created_at: datetime

    class Config:
        from_attributes = True
