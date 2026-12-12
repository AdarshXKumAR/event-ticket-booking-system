from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest

from app.exceptions.custom_exceptions import (
    BadRequestException,
    ConflictException,
    ResourceNotFoundException,
)
from app.schemas.event import AddSeatsRequest, EventCreate, EventUpdate
from app.services.event_service import (
    add_seats_to_event,
    create_event,
    delete_event,
    update_event,
)


def _future_dt(days: int = 7) -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=days)


def test_create_event_success():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    payload = EventCreate(
        event_code="CONF-2026",
        name="Python Summit",
        venue="Bangalore Convention Center",
        category="conference",
        event_datetime=_future_dt(),
        ticket_price=Decimal("1499.50"),
        available_seats=100,
    )

    created = create_event(payload, db)

    assert created.event_code == "CONF-2026"
    assert created.ticket_price == Decimal("1499.50")
    assert created.available_seats == 100
    db.add.assert_called_once()
    db.commit.assert_called_once()


def test_create_event_rejects_duplicate_event_code():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = SimpleNamespace(
        id=1, event_code="CONF-2026"
    )

    payload = EventCreate(
        event_code="CONF-2026",
        name="Duplicate Summit",
        venue="Hall B",
        category="conference",
        event_datetime=_future_dt(),
        ticket_price=Decimal("500.00"),
        available_seats=50,
    )

    with pytest.raises(ConflictException, match="already exists"):
        create_event(payload, db)


def test_update_event_rejects_duplicate_event_code_from_other_event():
    existing_event = SimpleNamespace(
        id=1,
        event_code="EVT-001",
        name="Original",
        venue="Venue 1",
        category="concert",
        event_datetime=_future_dt(),
        ticket_price=Decimal("100.00"),
        available_seats=20,
    )
    other_event = SimpleNamespace(id=2, event_code="EVT-002")

    db = MagicMock()
    # First query finds existing_event by id; second finds other_event by event_code
    query_mock = db.query.return_value
    query_mock.filter.return_value.first.side_effect = [existing_event, other_event]

    payload = EventUpdate(
        event_code="EVT-002",
        name="Updated",
        venue="Venue 1",
        category="concert",
        event_datetime=_future_dt(),
        ticket_price=Decimal("100.00"),
        available_seats=20,
    )

    with pytest.raises(ConflictException, match="already exists"):
        update_event(1, payload, db)


def test_delete_event_rejects_when_bookings_exist():
    existing_event = SimpleNamespace(id=1, event_code="EVT-001")
    existing_booking = SimpleNamespace(id=10, event_id=1, status="CONFIRMED")

    db = MagicMock()
    db.query.return_value.filter.return_value.first.side_effect = [
        existing_event,
        existing_booking,
    ]

    with pytest.raises(ConflictException, match="existing bookings"):
        delete_event(1, db)


def test_delete_event_raises_not_found_when_missing():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    with pytest.raises(ResourceNotFoundException, match="Event not found"):
        delete_event(999, db)


def test_add_seats_increases_available_seats():
    existing_event = SimpleNamespace(id=1, available_seats=10)
    db = MagicMock()
    db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = (
        existing_event
    )

    updated = add_seats_to_event(1, AddSeatsRequest(seats=25), db)

    assert updated.available_seats == 35
    db.commit.assert_called_once()


def test_add_seats_rejects_invalid_seat_count_via_schema():
    with pytest.raises(Exception):
        AddSeatsRequest(seats=True)
    with pytest.raises(Exception):
        AddSeatsRequest(seats=0)
    with pytest.raises(Exception):
        AddSeatsRequest(seats=1.5)
