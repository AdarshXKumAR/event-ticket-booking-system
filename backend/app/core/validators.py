from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from app.exceptions.custom_exceptions import BadRequestException


def to_utc(dt: datetime) -> datetime:
    """Normalize a naive or timezone-aware datetime to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def validate_strict_int(value: Any, field_name: str = "value", min_value: int = 0) -> int:
    """Validate that value is strictly an int (not bool/float/str) and >= min_value."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise BadRequestException(f"{field_name} must be a whole number")
    if value < min_value:
        raise BadRequestException(f"{field_name} must be at least {min_value}")
    return value


def validate_positive_integer(value: Any, field_name: str = "value") -> int:
    """Validate that value is strictly an int (not bool/float/str) and >= 1."""
    return validate_strict_int(value, field_name=field_name, min_value=1)


def validate_non_negative_decimal(value: Decimal, field_name: str = "value") -> Decimal:
    """Validate that a monetary decimal value is non-negative."""
    if value < Decimal("0"):
        raise BadRequestException(f"{field_name} cannot be negative")
    return value
