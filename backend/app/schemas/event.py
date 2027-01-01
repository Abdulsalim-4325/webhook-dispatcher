import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class EventCreate(BaseModel):
    event_type: str = Field(..., min_length=2, max_length=100, examples=["payment.completed"])
    idempotency_key: str = Field(..., min_length=8, max_length=255, examples=["evt_idemp_12345678"])
    payload: dict[str, Any] = Field(..., examples=[{"order_id": "ord_123", "amount": 4999}])


class EventResponse(BaseModel):
    id: uuid.UUID
    event_type: str
    idempotency_key: str
    payload: dict[str, Any]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
