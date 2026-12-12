from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator


class BookingCreate(BaseModel):
    tickets: int

    @field_validator("tickets", mode="before")
    @classmethod
    def validate_tickets(cls, value: Any) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("tickets must be a whole number")
        if value < 1:
            raise ValueError("tickets must be at least 1")
        return value


class BookingEventSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_datetime: datetime
    ticket_price: Decimal


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    tickets: int
    unit_price: Decimal
    total_price: Decimal
    booked_at: datetime
    status: str
    event: BookingEventSummary | None = None
