from decimal import Decimal
import pytest

from app.exceptions.custom_exceptions import BadRequestException
from app.core.validators import validate_positive_integer, validate_non_negative_decimal


class TestTicketQuantityValidation:
    def test_valid_ticket_quantities(self):
        assert validate_positive_integer(1, "tickets") == 1
        assert validate_positive_integer(5, "tickets") == 5

    def test_rejects_zero_tickets(self):
        with pytest.raises(BadRequestException, match="at least 1"):
            validate_positive_integer(0, "tickets")

    def test_rejects_negative_tickets(self):
        with pytest.raises(BadRequestException, match="at least 1"):
            validate_positive_integer(-3, "tickets")

    @pytest.mark.parametrize("invalid_bool", [True, False])
    def test_rejects_boolean_tickets(self, invalid_bool):
        with pytest.raises(BadRequestException, match="whole number"):
            validate_positive_integer(invalid_bool, "tickets")

    @pytest.mark.parametrize("invalid_decimal", [1.5, 2.0, Decimal("2.5"), "2.5"])
    def test_rejects_decimal_and_string_tickets(self, invalid_decimal):
        with pytest.raises(BadRequestException, match="whole number"):
            validate_positive_integer(invalid_decimal, "tickets")

    def test_rejects_none_tickets(self):
        with pytest.raises(BadRequestException, match="whole number"):
            validate_positive_integer(None, "tickets")


class TestPriceValidation:
    def test_valid_decimal_price(self):
        assert validate_non_negative_decimal(Decimal("49.99"), "ticket_price") == Decimal("49.99")
        assert validate_non_negative_decimal(Decimal("0.00"), "ticket_price") == Decimal("0.00")

    def test_rejects_negative_price(self):
        with pytest.raises(BadRequestException, match="cannot be negative"):
            validate_non_negative_decimal(Decimal("-1.00"), "ticket_price")
