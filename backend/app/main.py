from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.exceptions.custom_exceptions import (
    BadRequestException,
    ConflictException,
    ForbiddenException,
    ResourceNotFoundException,
    UnauthorizedException,
)
from app.exceptions.handlers import (
    bad_request_handler,
    conflict_handler,
    forbidden_handler,
    resource_not_found_handler,
    unauthorized_handler,
)
from app.routers.auth import router as auth_router
from app.routers.bookings import router as booking_router
from app.routers.events import router as event_router

app = FastAPI(
    title="Event Ticket Booking System API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(event_router)
app.include_router(booking_router)

app.add_exception_handler(ResourceNotFoundException, resource_not_found_handler)
app.add_exception_handler(BadRequestException, bad_request_handler)
app.add_exception_handler(ConflictException, conflict_handler)
app.add_exception_handler(UnauthorizedException, unauthorized_handler)
app.add_exception_handler(ForbiddenException, forbidden_handler)


@app.get("/health")
def health_check():
    return {"status": "OK"}
