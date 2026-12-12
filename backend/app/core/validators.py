from decimal import Decimal
from typing import Any

from app.exceptions.custom_exceptions import BadRequestException


def validate_positive_integer(value: Any, field_name: str = "value") -> int:
    """Validate that value is strictly an int (not bool/float/str) and >= 1."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise BadRequestException(f"{field_name} must be a whole number")
    if value < 1:
        raise BadRequestException(f"{field_name} must be at least 1")
    return value


def validate_non_negative_decimal(value: Decimal, field_name: str = "value") -> Decimal:
    """Validate that a monetary decimal value is non-negative."""
    if value < Decimal("0"):
        raise BadRequestException(f"{field_name} cannot be negative")
    return value
