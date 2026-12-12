from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.booking import BookingCreate, BookingResponse
from app.services.booking_service import book_tickets, cancel_booking, get_my_bookings

router = APIRouter(prefix="/api", tags=["Bookings"])


@router.post(
    "/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def book_event_tickets(
    event_id: int,
    payload: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return book_tickets(event_id=event_id, payload=payload, current_user=current_user, db=db)


@router.get("/bookings/me", response_model=list[BookingResponse])
def my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_my_bookings(current_user=current_user, db=db)


@router.post("/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_user_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return cancel_booking(booking_id=booking_id, current_user=current_user, db=db)
