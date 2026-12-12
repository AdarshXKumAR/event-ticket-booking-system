# Architecture & Engineering Decisions (`DECISIONS.md`)

This document records the key technical decisions made while building the **Event Ticket Booking System** backend, including alternatives considered, trade-offs, and verification strategies.

---

## 1. Why FastAPI instead of Flask?
- **Problem**: Need a Python web framework with clean request validation, automatic API docs, dependency injection, and clear separation between HTTP routing and business logic.
- **Chosen Solution**: **FastAPI** with Pydantic v2 schemas.
- **Why**: FastAPI automatically validates request bodies, query parameters, and response types using Pydantic, generates OpenAPI/Swagger documentation out of the box (`/docs`), and provides `Depends()` for clean authentication/role guards.
- **Alternatives Considered**: Flask (familiar, but requires extra libraries like Marshmallow/Flask-JWT-Extended for validation and OpenAPI), Django REST Framework (heavier setup for a focused API).
- **Trade-offs**: Slightly steeper learning curve for dependency injection (`Depends`), but significantly less boilerplate and fewer validation bugs.
- **How Tested**: Verified via FastAPI `TestClient` integration tests for status codes (`201`, `400`, `401`, `403`, `404`, `409`, `422`).

## 2. Why MySQL (InnoDB) instead of SQLite or PostgreSQL?
- **Problem**: The system requires strict ACID transactions, foreign keys, unique constraints, and protection against concurrent seat overselling.
- **Chosen Solution**: **MySQL 8.0** with the **InnoDB** storage engine.
- **Why**: MySQL is already familiar from coursework and supports row-level locking (`SELECT ... FOR UPDATE`), foreign key enforcement, and unique indexes under InnoDB. In-memory SQLite cannot validate real multi-connection row locking.
- **Alternatives Considered**: SQLite (single-writer file lock; unsuitable for real concurrency testing), PostgreSQL (excellent, but MySQL aligned better with existing experience and local setup).
- **Trade-offs**: Requires a running MySQL server for integration tests; solved via a dedicated `event_booking_test_db` schema.
- **How Tested**: Verified with concurrent multi-threaded requests against MySQL InnoDB (`test_concurrent_booking_never_oversells_on_mysql_innodb`).

## 3. Why SQLAlchemy ORM + Alembic?
- **Problem**: Need structured database access without raw SQL string concatenation (SQL injection risk) and repeatable schema migrations.
- **Chosen Solution**: **SQLAlchemy 2.0** ORM with **Alembic** migrations.
- **Why**: SQLAlchemy models map cleanly to InnoDB tables (`User`, `Event`, `Booking`), parameterize all queries safely, and expose `.with_for_update()` for row-level locks. Alembic tracks schema changes cleanly in versioned migration scripts.
- **Alternatives Considered**: Raw `pymysql` queries (verbose, manual migration scripts).
- **Trade-offs**: ORM queries require understanding session lifecycle and transactions (`commit()` / `rollback()`).
- **How Tested**: Verified schema creation via Alembic and CRUD/locking behavior in integration tests.

## 4. Why JWT Authentication & Server-Side Roles?
- **Problem**: Protect endpoints statelessly and enforce `USER` vs `ADMIN` permissions without trusting client-sent role fields.
- **Chosen Solution**: **JWT (HS256)** access tokens containing `sub` (user ID) and `role`, with `get_current_user` re-querying the `users` table on every request and `register_user` hardcoding `role="USER"`.
- **Why**: Even if a client sends `"role": "ADMIN"` during registration, the backend ignores it and assigns `"USER"`. Admin checks read `current_user.role` from MySQL, not from an unverified payload.
- **Alternatives Considered**: Server-side sessions (stateful, harder to pair cleanly with a decoupled React SPA).
- **Trade-offs**: Short-lived access tokens cannot be individually revoked before expiry without a blocklist, so `ACCESS_TOKEN_EXPIRE_MINUTES` is kept bounded.
- **How Tested**: Unit tests (`test_security.py`, `test_auth_service.py`) and API integration tests (`401` for missing/invalid/expired tokens, `403` for non-admin actions).

## 5. Why Separate Routers, Schemas, Services, and Core Modules?
- **Problem**: Putting SQL queries and business rules inside FastAPI route handlers makes code hard to test and maintain.
- **Chosen Solution**: Layered architecture (`routers/` -> `schemas/` -> `services/` -> `models/` + `core/`).
- **Why**: Routers handle HTTP parsing/status codes; schemas handle Pydantic input/output validation; services enforce business rules and transactions; models define DB structure. Each layer follows the Single Responsibility Principle.
- **Alternatives Considered**: Monolithic route functions (faster initially, painful to unit-test).
- **Trade-offs**: More files, but service functions can be unit-tested in isolation in milliseconds.
- **How Tested**: Unit tests target `core/validators.py`, `core/security.py`, and `services/*`, while integration tests test full HTTP + DB flows.

## 6. How Do We Prevent Overselling Under Concurrency?
- **Problem**: Two users booking the last remaining seat at the exact same millisecond could both read `available_seats == 1` and create 2 bookings (`available_seats` becomes `-1`).
- **Chosen Solution**: **Pessimistic Row-Level Locking** using MySQL InnoDB transactions + `SELECT ... FOR UPDATE` (`db.query(Event).filter(Event.id == event_id).with_for_update().first()`).
- **Why**: InnoDB places an exclusive write lock on the selected `events` row until `commit()` or `rollback()`. The second concurrent transaction waits until the first finishes, reads the updated `available_seats == 0`, receives `409 Conflict`, and rolls back.
- **Alternatives Considered**: Optimistic locking with a `version` column (requires retry loops on conflict), atomic `UPDATE ... WHERE available_seats >= tickets` without locking the row beforehand (works, though `FOR UPDATE` makes multi-step validation like past-event check + seat check + booking insert clean and sequential).
- **Trade-offs**: Concurrent bookings for the *same* event serialize on that single row lock, while bookings for *different* events run concurrently.
- **How Tested**: Multi-threaded `ThreadPoolExecutor` + `threading.Barrier(2)` integration test against MySQL InnoDB.

## 7. Why Preserve `unit_price` and `total_price` on `Booking`?
- **Problem**: If an admin updates an event's `ticket_price` later, past bookings must still reflect what the user actually paid at booking time.
- **Chosen Solution**: Snapshot `unit_price = event.ticket_price` and `total_price = unit_price * tickets` using `Decimal` (`NUMERIC(10, 2)`) inside the booking transaction.
- **Why**: `Decimal` avoids floating-point rounding bugs (e.g., `0.1 + 0.2 != 0.3`), and storing the price snapshot guarantees financial auditability even when event prices change.
- **Alternatives Considered**: Computing total dynamically by joining `events.ticket_price` (incorrect if ticket price changes later).
- **Trade-offs**: Slight denormalization on `bookings`, which is essential for historical accuracy.
- **How Tested**: Integration test updates `ticket_price` after booking and verifies `GET /api/bookings/me` still returns the original `unit_price` and `total_price`.
