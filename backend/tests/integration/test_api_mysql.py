from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import threading

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.main import app
from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User
from tests.integration.conftest import auth_headers_for


def _future_iso(days: int = 5) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def _past_naive(days: int = 1) -> datetime:
    return (datetime.now(timezone.utc) - timedelta(days=days)).replace(tzinfo=None)


def _future_naive(days: int = 5) -> datetime:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(tzinfo=None)


class TestAuthAPI:
    def test_register_hashes_password_and_ignores_client_role(
        self, client: TestClient, db_session: Session
    ):
        resp = client.post(
            "/api/auth/register",
            json={
                "name": "Alice",
                "email": "alice@example.com",
                "password": "Password123!",
                "role": "ADMIN",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["email"] == "alice@example.com"
        assert data["role"] == "USER"

        user_in_db = db_session.query(User).filter(User.email == "alice@example.com").first()
        assert user_in_db is not None
        assert user_in_db.password_hash != "Password123!"
        assert user_in_db.role == "USER"

    def test_register_duplicate_and_invalid_email(self, client: TestClient):
        payload = {"name": "Bob", "email": "bob@example.com", "password": "Password123!"}
        assert client.post("/api/auth/register", json=payload).status_code == 201
        assert client.post("/api/auth/register", json=payload).status_code == 409

        bad = {"name": "Bob", "email": "not-an-email", "password": "Password123!"}
        assert client.post("/api/auth/register", json=bad).status_code == 422

    def test_login_success_and_invalid_credentials(
        self, client: TestClient, regular_user: User
    ):
        ok = client.post(
            "/api/auth/login",
            json={"email": regular_user.email, "password": "UserPass123!"},
        )
        assert ok.status_code == 200
        assert ok.json()["token_type"] == "bearer"
        assert ok.json()["user"]["role"] == "USER"

        bad = client.post(
            "/api/auth/login",
            json={"email": regular_user.email, "password": "WrongPassword"},
        )
        assert bad.status_code == 401

    def test_missing_invalid_and_expired_jwt(self, client: TestClient, regular_user: User):
        assert client.get("/api/events").status_code == 401
        assert (
            client.get("/api/events", headers={"Authorization": "Bearer invalid.jwt.here"}).status_code
            == 401
        )

        expired = create_access_token(
            {"sub": str(regular_user.id), "role": "USER"},
            expires_delta=timedelta(seconds=-10),
        )
        assert (
            client.get("/api/events", headers={"Authorization": f"Bearer {expired}"}).status_code
            == 401
        )

    def test_admin_authorization_enforced(self, client: TestClient, regular_user: User):
        resp = client.post(
            "/api/events",
            headers=auth_headers_for(regular_user),
            json={
                "event_code": "EVT-UNAUTH",
                "name": "Blocked",
                "venue": "Hall",
                "category": "concert",
                "event_datetime": _future_iso(),
                "ticket_price": "100.00",
                "available_seats": 10,
            },
        )
        assert resp.status_code == 403


class TestEventsAPI:
    def test_event_crud_add_seats_and_upcoming_filter(
        self, client: TestClient, admin_user: User, regular_user: User, db_session: Session
    ):
        admin_headers = auth_headers_for(admin_user)
        user_headers = auth_headers_for(regular_user)

        # Past event directly in DB to verify GET /api/events excludes past events
        past_evt = Event(
            event_code="PAST-1",
            name="Past Show",
            venue="Old Hall",
            category="theatre",
            event_datetime=_past_naive(2),
            ticket_price=Decimal("50.00"),
            available_seats=20,
        )
        db_session.add(past_evt)
        db_session.commit()

        # Create upcoming event
        create_resp = client.post(
            "/api/events",
            headers=admin_headers,
            json={
                "event_code": "ROCK-2026",
                "name": "Rock Concert",
                "venue": "City Arena",
                "category": "concert",
                "event_datetime": _future_iso(10),
                "ticket_price": "79.99",
                "available_seats": 50,
            },
        )
        assert create_resp.status_code == 201
        event_id = create_resp.json()["id"]

        # Duplicate event_code rejected
        dup_resp = client.post(
            "/api/events",
            headers=admin_headers,
            json={
                "event_code": "ROCK-2026",
                "name": "Another",
                "venue": "Other",
                "category": "concert",
                "event_datetime": _future_iso(12),
                "ticket_price": "25.00",
                "available_seats": 10,
            },
        )
        assert dup_resp.status_code == 409

        # Upcoming events only
        list_resp = client.get("/api/events", headers=user_headers)
        assert list_resp.status_code == 200
        codes = [e["event_code"] for e in list_resp.json()]
        assert "ROCK-2026" in codes
        assert "PAST-1" not in codes

        # Update event
        upd_resp = client.put(
            f"/api/events/{event_id}",
            headers=admin_headers,
            json={"name": "Rock Concert Live", "ticket_price": "89.99"},
        )
        assert upd_resp.status_code == 200
        assert upd_resp.json()["name"] == "Rock Concert Live"

        # Add seats
        seats_resp = client.post(
            f"/api/events/{event_id}/add-seats",
            headers=admin_headers,
            json={"seats": 25},
        )
        assert seats_resp.status_code == 200
        assert seats_resp.json()["available_seats"] == 75

        # Delete event without bookings succeeds
        del_resp = client.delete(f"/api/events/{event_id}", headers=admin_headers)
        assert del_resp.status_code == 200

    def test_search_events_by_all_filters(
        self, client: TestClient, admin_user: User, regular_user: User
    ):
        admin_headers = auth_headers_for(admin_user)
        user_headers = auth_headers_for(regular_user)

        t1 = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
        t2 = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()

        client.post(
            "/api/events",
            headers=admin_headers,
            json={
                "event_code": "TECH-1",
                "name": "AI Summit",
                "venue": "Tech Park",
                "category": "conference",
                "event_datetime": t1,
                "ticket_price": "150.00",
                "available_seats": 40,
            },
        )
        client.post(
            "/api/events",
            headers=admin_headers,
            json={
                "event_code": "SPORT-1",
                "name": "City Marathon",
                "venue": "Central Stadium",
                "category": "sports",
                "event_datetime": t2,
                "ticket_price": "30.00",
                "available_seats": 200,
            },
        )

        assert len(client.get("/api/events/search?name=Summit", headers=user_headers).json()) == 1
        assert len(client.get("/api/events/search?venue=Stadium", headers=user_headers).json()) == 1
        assert len(client.get("/api/events/search?category=conference", headers=user_headers).json()) == 1
        assert len(client.get("/api/events/search?min_price=100&max_price=200", headers=user_headers).json()) == 1

        start_q = (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()
        end_q = (datetime.now(timezone.utc) + timedelta(days=25)).isoformat()
        date_res = client.get(
            "/api/events/search",
            params={"start_date": start_q, "end_date": end_q},
            headers=user_headers,
        ).json()
        assert len(date_res) == 1
        assert date_res[0]["event_code"] == "SPORT-1"


class TestBookingsAndCancellationAPI:
    def test_booking_price_snapshot_and_validation(
        self, client: TestClient, admin_user: User, regular_user: User, db_session: Session
    ):
        admin_headers = auth_headers_for(admin_user)
        user_headers = auth_headers_for(regular_user)

        evt_resp = client.post(
            "/api/events",
            headers=admin_headers,
            json={
                "event_code": "SNAP-1",
                "name": "Jazz Night",
                "venue": "Blue Note",
                "category": "concert",
                "event_datetime": _future_iso(7),
                "ticket_price": "100.00",
                "available_seats": 10,
            },
        )
        event_id = evt_resp.json()["id"]

        # Reject invalid ticket inputs
        for bad_tickets in [0, -2, 1.5, True, False]:
            bad_resp = client.post(
                f"/api/events/{event_id}/book",
                headers=user_headers,
                json={"tickets": bad_tickets},
            )
            assert bad_resp.status_code == 422

        # Valid booking
        book_resp = client.post(
            f"/api/events/{event_id}/book",
            headers=user_headers,
            json={"tickets": 3},
        )
        assert book_resp.status_code == 201
        booking_data = book_resp.json()
        assert Decimal(booking_data["total_price"]) == Decimal("300.00")
        assert booking_data["status"] == "CONFIRMED"

        # Update event price later; historical booking must preserve original price
        client.put(
            f"/api/events/{event_id}",
            headers=admin_headers,
            json={"ticket_price": "200.00"},
        )
        me_resp = client.get("/api/bookings/me", headers=user_headers)
        assert me_resp.status_code == 200
        assert Decimal(me_resp.json()[0]["unit_price"]) == Decimal("100.00")
        assert Decimal(me_resp.json()[0]["total_price"]) == Decimal("300.00")

        # Event with bookings cannot be deleted
        assert client.delete(f"/api/events/{event_id}", headers=admin_headers).status_code == 409

    def test_past_event_booking_rejected_and_seats_unchanged(
        self, client: TestClient, regular_user: User, db_session: Session
    ):
        past_evt = Event(
            event_code="PAST-BOOK",
            name="Old Event",
            venue="Old Venue",
            category="sports",
            event_datetime=_past_naive(1),
            ticket_price=Decimal("40.00"),
            available_seats=15,
        )
        db_session.add(past_evt)
        db_session.commit()
        db_session.refresh(past_evt)

        resp = client.post(
            f"/api/events/{past_evt.id}/book",
            headers=auth_headers_for(regular_user),
            json={"tickets": 2},
        )
        assert resp.status_code == 400
        db_session.commit()
        db_session.refresh(past_evt)
        assert past_evt.available_seats == 15

    def test_concurrent_booking_never_oversells_on_mysql_innodb(
        self, client: TestClient, regular_user: User, second_user: User, db_session: Session
    ):
        evt = Event(
            event_code="LAST-SEAT",
            name="Sold Out Soon",
            venue="Main Hall",
            category="concert",
            event_datetime=_future_naive(3),
            ticket_price=Decimal("500.00"),
            available_seats=1,
        )
        db_session.add(evt)
        db_session.commit()
        db_session.refresh(evt)
        event_id = evt.id
        user_headers = [auth_headers_for(regular_user), auth_headers_for(second_user)]
        # Close the current REPEATABLE READ snapshot before concurrent requests run.
        db_session.commit()

        barrier = threading.Barrier(2)

        def attempt_book(headers: dict[str, str]) -> int:
            with TestClient(app) as local_client:
                barrier.wait()
                resp = local_client.post(
                    f"/api/events/{event_id}/book",
                    headers=headers,
                    json={"tickets": 1},
                )
                return resp.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(attempt_book, user_headers))

        assert sorted(statuses) == [201, 409]
        db_session.commit()
        updated_evt = db_session.query(Event).filter(Event.id == event_id).first()
        assert updated_evt.available_seats == 0
        bookings_count = db_session.query(Booking).filter(Booking.event_id == event_id).count()
        assert bookings_count == 1

    def test_cancellation_flow_and_edge_cases(
        self, client: TestClient, regular_user: User, second_user: User, db_session: Session
    ):
        evt = Event(
            event_code="CANCEL-1",
            name="Theatre Play",
            venue="City Stage",
            category="theatre",
            event_datetime=_future_naive(4),
            ticket_price=Decimal("120.00"),
            available_seats=10,
        )
        db_session.add(evt)
        db_session.commit()
        db_session.refresh(evt)
        db_session.commit()

        book_resp = client.post(
            f"/api/events/{evt.id}/book",
            headers=auth_headers_for(regular_user),
            json={"tickets": 4},
        )
        booking_id = book_resp.json()["id"]

        db_session.commit()
        assert db_session.query(Event).filter(Event.id == evt.id).first().available_seats == 6

        # Non-owner cannot cancel
        non_owner_resp = client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers=auth_headers_for(second_user),
        )
        assert non_owner_resp.status_code == 403

        # Owner cancels before event starts
        cancel_resp = client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers=auth_headers_for(regular_user),
        )
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == "CANCELLED"

        db_session.commit()
        assert db_session.query(Event).filter(Event.id == evt.id).first().available_seats == 10

        # Double cancellation rejected and seat count unchanged
        double_resp = client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers=auth_headers_for(regular_user),
        )
        assert double_resp.status_code == 400
        db_session.commit()
        assert db_session.query(Event).filter(Event.id == evt.id).first().available_seats == 10

    def test_cancel_after_event_started_rejected(
        self, client: TestClient, regular_user: User, db_session: Session
    ):
        evt = Event(
            event_code="STARTED-1",
            name="Already Started",
            venue="Hall",
            category="conference",
            event_datetime=_past_naive(1),
            ticket_price=Decimal("50.00"),
            available_seats=5,
        )
        db_session.add(evt)
        db_session.commit()
        db_session.refresh(evt)

        booking = Booking(
            user_id=regular_user.id,
            event_id=evt.id,
            tickets=2,
            unit_price=Decimal("50.00"),
            total_price=Decimal("100.00"),
            status="CONFIRMED",
        )
        db_session.add(booking)
        db_session.commit()
        db_session.refresh(booking)
        db_session.commit()

        resp = client.post(
            f"/api/bookings/{booking.id}/cancel",
            headers=auth_headers_for(regular_user),
        )
        assert resp.status_code == 400
        db_session.commit()
        assert db_session.query(Event).filter(Event.id == evt.id).first().available_seats == 5
