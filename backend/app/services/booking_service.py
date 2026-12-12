from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session, joinedload

from app.core.validators import to_utc, validate_positive_integer
from app.exceptions.custom_exceptions import (
    BadRequestException,
    ConflictException,
    ForbiddenException,
    ResourceNotFoundException,
)
from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User
from app.schemas.booking import BookingCreate


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def book_tickets(
    event_id: int,
    payload: BookingCreate,
    current_user: User,
    db: Session,
) -> Booking:
    tickets = validate_positive_integer(payload.tickets, "tickets")

    try:
        # Lock the event row in InnoDB so concurrent requests serialize on available_seats.
        event = (
            db.query(Event)
            .filter(Event.id == event_id)
            .with_for_update()
            .first()
        )
        if not event:
            raise ResourceNotFoundException("Event not found")

        if to_utc(event.event_datetime) <= _now_utc():
            raise BadRequestException("Cannot book tickets for a past event")

        if event.available_seats < tickets:
            raise ConflictException(
                f"Not enough seats available (requested {tickets}, available {event.available_seats})"
            )

        unit_price = Decimal(str(event.ticket_price))
        total_price = unit_price * tickets

        event.available_seats -= tickets
        booking = Booking(
            user_id=current_user.id,
            event_id=event.id,
            tickets=tickets,
            unit_price=unit_price,
            total_price=total_price,
            booked_at=_now_utc().replace(tzinfo=None),
            status="CONFIRMED",
        )
        db.add(booking)
        db.commit()
        db.refresh(booking)
        return booking
    except Exception:
        db.rollback()
        raise


def get_my_bookings(current_user: User, db: Session) -> list[Booking]:
    return (
        db.query(Booking)
        .options(joinedload(Booking.event))
        .filter(Booking.user_id == current_user.id)
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
        .all()
    )


def cancel_booking(
    booking_id: int,
    current_user: User,
    db: Session,
) -> Booking:
    try:
        booking = (
            db.query(Booking)
            .filter(Booking.id == booking_id)
            .with_for_update()
            .first()
        )
        if not booking:
            raise ResourceNotFoundException("Booking not found")

        if booking.user_id != current_user.id:
            raise ForbiddenException("You can only cancel your own bookings")

        if booking.status == "CANCELLED":
            raise BadRequestException("Booking is already cancelled")

        event = (
            db.query(Event)
            .filter(Event.id == booking.event_id)
            .with_for_update()
            .first()
        )
        if not event:
            raise ResourceNotFoundException("Event not found")

        if to_utc(event.event_datetime) <= _now_utc():
            raise BadRequestException("Cannot cancel booking after the event has already started")

        booking.status = "CANCELLED"
        event.available_seats += booking.tickets

        db.commit()
        db.refresh(booking)
        return booking
    except Exception:
        db.rollback()
        raise
