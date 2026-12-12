from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.validators import to_utc


def _strip_non_empty(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be blank")
    return cleaned


def _validate_strict_int_field(value: Any, min_value: int, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field_name} must be a whole number")
    if value < min_value:
        raise ValueError(f"{field_name} must be at least {min_value}")
    return value


class EventCreate(BaseModel):
    event_code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=150)
    venue: str = Field(..., min_length=1, max_length=255)
    category: str = Field(..., min_length=1, max_length=100)
    event_datetime: datetime
    ticket_price: Decimal = Field(..., ge=Decimal("0"), max_digits=10, decimal_places=2)
    available_seats: int

    @field_validator("event_code")
    @classmethod
    def clean_event_code(cls, value: str) -> str:
        return _strip_non_empty(value, "event_code")

    @field_validator("name", "venue", "category")
    @classmethod
    def clean_text_fields(cls, value: str) -> str:
        return _strip_non_empty(value, "Field")

    @field_validator("event_datetime")
    @classmethod
    def normalize_datetime(cls, value: datetime) -> datetime:
        return to_utc(value)

    @field_validator("available_seats", mode="before")
    @classmethod
    def validate_available_seats(cls, value: Any) -> int:
        return _validate_strict_int_field(value, min_value=0, field_name="available_seats")


class EventUpdate(BaseModel):
    event_code: str | None = Field(default=None, min_length=1, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=150)
    venue: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    event_datetime: datetime | None = None
    ticket_price: Decimal | None = Field(
        default=None, ge=Decimal("0"), max_digits=10, decimal_places=2
    )
    available_seats: int | None = None

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_non_empty(value, "Field")

    @field_validator("event_datetime")
    @classmethod
    def normalize_datetime(cls, value: datetime | None) -> datetime | None:
        return to_utc(value) if value is not None else None

    @field_validator("available_seats", mode="before")
    @classmethod
    def validate_available_seats(cls, value: Any) -> int | None:
        if value is None:
            return None
        return _validate_strict_int_field(value, min_value=0, field_name="available_seats")


class AddSeatsRequest(BaseModel):
    seats: int

    @field_validator("seats", mode="before")
    @classmethod
    def validate_seats(cls, value: Any) -> int:
        return _validate_strict_int_field(value, min_value=1, field_name="seats")


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    event_datetime: datetime
    ticket_price: Decimal
    available_seats: int
    created_at: datetime
