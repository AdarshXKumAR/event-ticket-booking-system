from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.user import User
from app.schemas.event import AddSeatsRequest, EventCreate, EventResponse, EventUpdate
from app.services.event_service import (
    add_seats_to_event,
    create_event,
    delete_event,
    list_upcoming_events,
    search_events,
    update_event,
)

router = APIRouter(prefix="/api/events", tags=["Events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def add_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    return create_event(payload, db)


@router.get("", response_model=list[EventResponse])
def get_upcoming_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_upcoming_events(db)


@router.get("/search", response_model=list[EventResponse])
def search_for_events(
    name: str | None = Query(default=None),
    venue: str | None = Query(default=None),
    category: str | None = Query(default=None),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    min_price: Decimal | None = Query(default=None, ge=Decimal("0")),
    max_price: Decimal | None = Query(default=None, ge=Decimal("0")),
    upcoming_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return search_events(
        db=db,
        name=name,
        venue=venue,
        category=category,
        start_date=start_date,
        end_date=end_date,
        min_price=min_price,
        max_price=max_price,
        upcoming_only=upcoming_only,
    )


@router.put("/{event_id}", response_model=EventResponse)
def edit_event(
    event_id: int,
    payload: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    return update_event(event_id, payload, db)


@router.delete("/{event_id}")
def remove_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    return delete_event(event_id, db)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: int,
    payload: AddSeatsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    return add_seats_to_event(event_id, payload, db)
