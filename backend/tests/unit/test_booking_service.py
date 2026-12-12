from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest

from app.exceptions.custom_exceptions import (
    BadRequestException,
    ConflictException,
    ForbiddenException,
    ResourceNotFoundException,
)
from app.schemas.booking import BookingCreate
from app.services.booking_service import book_tickets, cancel_booking


def _future_dt(days: int = 5) -> datetime:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(tzinfo=None)


def _past_dt(days: int = 1) -> datetime:
    return (datetime.now(timezone.utc) - timedelta(days=days)).replace(tzinfo=None)


class TestBookingCreation:
    def test_booking_create_schema_rejects_invalid_ticket_counts(self):
        for bad in [0, -1, True, False, 1.5, "2"]:
            with pytest.raises(Exception):
                BookingCreate(tickets=bad)

    def test_book_tickets_success_reduces_seats_and_calculates_total(self):
        event = SimpleNamespace(
            id=1,
            event_datetime=_future_dt(),
            ticket_price=Decimal("250.50"),
            available_seats=10,
        )
        user = SimpleNamespace(id=7, role="USER")

        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = (
            event
        )

        booking = book_tickets(event_id=1, payload=BookingCreate(tickets=3), current_user=user, db=db)

        assert event.available_seats == 7
        assert booking.tickets == 3
        assert booking.unit_price == Decimal("250.50")
        assert booking.total_price == Decimal("751.50")
        assert booking.status == "CONFIRMED"
        db.add.assert_called_once()
        db.commit.assert_called_once()

    def test_book_tickets_rejects_insufficient_seats_without_changing_seats(self):
        event = SimpleNamespace(
            id=1,
            event_datetime=_future_dt(),
            ticket_price=Decimal("100.00"),
            available_seats=1,
        )
        user = SimpleNamespace(id=7, role="USER")

        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = (
            event
        )

        with pytest.raises(ConflictException, match="Not enough seats"):
            book_tickets(event_id=1, payload=BookingCreate(tickets=2), current_user=user, db=db)

        assert event.available_seats == 1
        db.rollback.assert_called_once()

    def test_book_tickets_rejects_past_event(self):
        event = SimpleNamespace(
            id=1,
            event_datetime=_past_dt(),
            ticket_price=Decimal("100.00"),
            available_seats=10,
        )
        user = SimpleNamespace(id=7, role="USER")

        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = (
            event
        )

        with pytest.raises(BadRequestException, match="past event"):
            book_tickets(event_id=1, payload=BookingCreate(tickets=1), current_user=user, db=db)

        assert event.available_seats == 10
        db.rollback.assert_called_once()

    def test_book_tickets_rolls_back_on_commit_error(self):
        event = SimpleNamespace(
            id=1,
            event_datetime=_future_dt(),
            ticket_price=Decimal("100.00"),
            available_seats=5,
        )
        user = SimpleNamespace(id=7, role="USER")

        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = (
            event
        )
        db.commit.side_effect = RuntimeError("DB failure")

        with pytest.raises(RuntimeError):
            book_tickets(event_id=1, payload=BookingCreate(tickets=2), current_user=user, db=db)

        db.rollback.assert_called_once()


class TestBookingCancellation:
    def test_cancel_booking_success_restores_seats(self):
        booking = SimpleNamespace(id=10, user_id=7, event_id=1, tickets=2, status="CONFIRMED")
        event = SimpleNamespace(id=1, event_datetime=_future_dt(), available_seats=8)
        user = SimpleNamespace(id=7, role="USER")

        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.side_effect = [
            booking,
            event,
        ]

        cancelled = cancel_booking(booking_id=10, current_user=user, db=db)

        assert cancelled.status == "CANCELLED"
        assert event.available_seats == 10
        db.commit.assert_called_once()

    def test_cancel_booking_rejects_non_owner(self):
        booking = SimpleNamespace(id=10, user_id=7, event_id=1, tickets=2, status="CONFIRMED")
        other_user = SimpleNamespace(id=99, role="USER")

        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = (
            booking
        )

        with pytest.raises(ForbiddenException, match="own bookings"):
            cancel_booking(booking_id=10, current_user=other_user, db=db)

        db.rollback.assert_called_once()

    def test_cancel_booking_rejects_double_cancellation(self):
        booking = SimpleNamespace(id=10, user_id=7, event_id=1, tickets=2, status="CANCELLED")
        user = SimpleNamespace(id=7, role="USER")

        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = (
            booking
        )

        with pytest.raises(BadRequestException, match="already cancelled"):
            cancel_booking(booking_id=10, current_user=user, db=db)

        db.rollback.assert_called_once()

    def test_cancel_booking_rejects_after_event_started(self):
        booking = SimpleNamespace(id=10, user_id=7, event_id=1, tickets=2, status="CONFIRMED")
        event = SimpleNamespace(id=1, event_datetime=_past_dt(), available_seats=8)
        user = SimpleNamespace(id=7, role="USER")

        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.side_effect = [
            booking,
            event,
        ]

        with pytest.raises(BadRequestException, match="already started"):
            cancel_booking(booking_id=10, current_user=user, db=db)

        assert event.available_seats == 8
        db.rollback.assert_called_once()

    def test_cancel_booking_raises_not_found(self):
        user = SimpleNamespace(id=7, role="USER")
        db = MagicMock()
        db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = (
            None
        )

        with pytest.raises(ResourceNotFoundException, match="Booking not found"):
            cancel_booking(booking_id=999, current_user=user, db=db)
