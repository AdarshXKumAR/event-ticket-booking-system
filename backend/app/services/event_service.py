from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.validators import to_utc, validate_positive_integer
from app.exceptions.custom_exceptions import ConflictException, ResourceNotFoundException
from app.models.booking import Booking
from app.models.event import Event
from app.schemas.event import AddSeatsRequest, EventCreate, EventUpdate


def _utc_now_naive() -> datetime:
    # MySQL DATETIME stores naive UTC timestamps; comparing naive UTC avoids driver mismatch.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _to_db_utc(dt: datetime) -> datetime:
    return to_utc(dt).replace(tzinfo=None)


def create_event(payload: EventCreate, db: Session) -> Event:
    existing = db.query(Event).filter(Event.event_code == payload.event_code).first()
    if existing:
        raise ConflictException(f"Event with code '{payload.event_code}' already exists")

    new_event = Event(
        event_code=payload.event_code,
        name=payload.name,
        venue=payload.venue,
        category=payload.category,
        event_datetime=_to_db_utc(payload.event_datetime),
        ticket_price=payload.ticket_price,
        available_seats=payload.available_seats,
    )

    db.add(new_event)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictException(
            f"Event with code '{payload.event_code}' already exists"
        ) from exc

    db.refresh(new_event)
    return new_event


def list_upcoming_events(db: Session) -> list[Event]:
    now = _utc_now_naive()
    return (
        db.query(Event)
        .filter(Event.event_datetime > now)
        .order_by(Event.event_datetime.asc())
        .all()
    )


def search_events(
    db: Session,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    upcoming_only: bool = True,
) -> list[Event]:
    query = db.query(Event)

    if upcoming_only:
        query = query.filter(Event.event_datetime > _utc_now_naive())
    if name:
        query = query.filter(Event.name.ilike(f"%{name.strip()}%"))
    if venue:
        query = query.filter(Event.venue.ilike(f"%{venue.strip()}%"))
    if category:
        query = query.filter(Event.category.ilike(f"%{category.strip()}%"))
    if start_date is not None:
        query = query.filter(Event.event_datetime >= _to_db_utc(start_date))
    if end_date is not None:
        query = query.filter(Event.event_datetime <= _to_db_utc(end_date))
    if min_price is not None:
        query = query.filter(Event.ticket_price >= min_price)
    if max_price is not None:
        query = query.filter(Event.ticket_price <= max_price)

    return query.order_by(Event.event_datetime.asc()).all()


def update_event(event_id: int, payload: EventUpdate, db: Session) -> Event:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise ResourceNotFoundException("Event not found")

    if payload.event_code is not None and payload.event_code != event.event_code:
        duplicate = (
            db.query(Event)
            .filter(Event.event_code == payload.event_code, Event.id != event_id)
            .first()
        )
        if duplicate:
            raise ConflictException(
                f"Event with code '{payload.event_code}' already exists"
            )
        event.event_code = payload.event_code

    if payload.name is not None:
        event.name = payload.name
    if payload.venue is not None:
        event.venue = payload.venue
    if payload.category is not None:
        event.category = payload.category
    if payload.event_datetime is not None:
        event.event_datetime = _to_db_utc(payload.event_datetime)
    if payload.ticket_price is not None:
        event.ticket_price = payload.ticket_price
    if payload.available_seats is not None:
        event.available_seats = payload.available_seats

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictException("Event code already exists") from exc

    db.refresh(event)
    return event


def delete_event(event_id: int, db: Session) -> dict[str, str]:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise ResourceNotFoundException("Event not found")

    has_bookings = db.query(Booking).filter(Booking.event_id == event_id).first()
    if has_bookings:
        raise ConflictException("Cannot delete event with existing bookings")

    db.delete(event)
    db.commit()
    return {"message": "Event deleted successfully"}


def add_seats_to_event(event_id: int, payload: AddSeatsRequest, db: Session) -> Event:
    seats_to_add = validate_positive_integer(payload.seats, "seats")

    event = (
        db.query(Event)
        .filter(Event.id == event_id)
        .with_for_update()
        .first()
    )
    if not event:
        raise ResourceNotFoundException("Event not found")

    event.available_seats += seats_to_add
    db.commit()
    db.refresh(event)
    return event
