# Event Ticket Booking System — Backend

A RESTful backend API for an **Event Ticket Booking System** built with **FastAPI**, **SQLAlchemy 2.0**, **Alembic**, and **MySQL (InnoDB)**, following strict **Test-Driven Development (Red-Green-Refactor)** and clean layered architecture.

---

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| Web Framework | FastAPI 0.116 |
| Database | MySQL 8.0 (InnoDB engine) |
| ORM | SQLAlchemy 2.0 + PyMySQL |
| Migrations | Alembic |
| Auth & Security | JWT (`python-jose`), `bcrypt` via `passlib` |
| Validation | Pydantic v2 |
| Testing | `pytest`, FastAPI `TestClient` |

---

## Backend Architecture

```text
event-ticket-booking-system/
├── backend/
│   ├── alembic/
│   │   ├── versions/
│   │   │   └── 20261212_0001_initial_schema.py
│   │   └── env.py
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py          # Environment configuration
│   │   │   ├── database.py        # SQLAlchemy engine & session dependency
│   │   │   ├── security.py        # Password hashing & JWT helpers
│   │   │   └── validators.py      # Strict integer, price & UTC helpers
│   │   ├── dependencies/
│   │   │   └── auth.py            # get_current_user & require_admin guards
│   │   ├── exceptions/
│   │   │   ├── custom_exceptions.py
│   │   │   └── handlers.py        # Consistent HTTP error responses
│   │   ├── models/
│   │   │   ├── user.py            # User table (InnoDB)
│   │   │   ├── event.py           # Event table (InnoDB)
│   │   │   └── booking.py         # Booking table (InnoDB)
│   │   ├── routers/
│   │   │   ├── auth.py            # /api/auth/*
│   │   │   ├── events.py          # /api/events/*
│   │   │   └── bookings.py        # /api/events/{id}/book & /api/bookings/*
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── event.py
│   │   │   └── booking.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── event_service.py
│   │   │   └── booking_service.py
│   │   └── main.py
│   ├── tests/
│   │   ├── unit/
│   │   └── integration/
│   ├── .env.example
│   ├── alembic.ini
│   ├── pytest.ini
│   └── requirements.txt
├── prompts/                       # Complete exported AI session logs
├── DECISIONS.md
└── README.md
```

---

## Database Schema (MySQL InnoDB)

- **`users`**: `id` (PK), `name`, `email` (UNIQUE), `password_hash`, `role` (`USER` / `ADMIN`), `created_at`
- **`events`**: `id` (PK), `event_code` (UNIQUE), `name`, `venue`, `category`, `event_datetime`, `ticket_price` (`DECIMAL(10,2)`), `available_seats`, `created_at`
- **`bookings`**: `id` (PK), `user_id` (FK -> `users.id`), `event_id` (FK -> `events.id`), `tickets`, `unit_price` (`DECIMAL(10,2)`), `total_price` (`DECIMAL(10,2)`), `booked_at`, `status` (`CONFIRMED` / `CANCELLED`)

---

## Setup & Running Locally

### 1. Create Virtual Environment & Install Dependencies
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` inside `backend/` and fill in your MySQL credentials:
```env
DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/event_booking_db
TEST_DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/event_booking_test_db
SECRET_KEY=replace-with-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### 3. Create MySQL Databases & Run Migrations
```sql
CREATE DATABASE IF NOT EXISTS event_booking_db;
CREATE DATABASE IF NOT EXISTS event_booking_test_db;
```
```powershell
cd backend
.\venv\Scripts\alembic.exe upgrade head
```

### 4. Start the API Server
```powershell
cd backend
.\venv\Scripts\uvicorn.exe app.main:app --reload
```
Swagger UI: `http://127.0.0.1:8000/docs`

---

## API Endpoints

### Auth
- `POST /api/auth/register` — Register a new user (`role` is always enforced as `USER` server-side)
- `POST /api/auth/login` — Authenticate and receive JWT access token

### Events (Protected)
- `POST /api/events` — Create event (**Admin only**)
- `GET /api/events` — List all upcoming events (excludes past events)
- `GET /api/events/search` — Search by `name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price`
- `PUT /api/events/{id}` — Update event (**Admin only**)
- `DELETE /api/events/{id}` — Delete event if no bookings reference it (**Admin only**)
- `POST /api/events/{id}/add-seats` — Atomically add seats (**Admin only**)

### Bookings (Protected)
- `POST /api/events/{id}/book` — Book `{ "tickets": N }` atomically with InnoDB `FOR UPDATE` row locking
- `GET /api/bookings/me` — View bookings for the logged-in user
- `POST /api/bookings/{id}/cancel` — Cancel booking before event start and restore seats

---

## Testing

### Unit Tests (No DB required)
```powershell
cd backend
.\venv\Scripts\python.exe -m pytest tests\unit -v
```
Current observed result: **38 passed**.

### Full Suite Including MySQL InnoDB Integration Tests
Ensure `event_booking_test_db` exists and `TEST_DATABASE_URL` is configured in `backend/.env`, then run:
```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -v
```
Latest observed full test run: **50 passed** (38 unit tests + 12 MySQL InnoDB integration & concurrency tests in `18.79s`).

---

## My AI Usage

- **AI Tool Used**: Google Antigravity
- **How It Was Used**:
  - Reviewed the prior `Event-Management-System-FastAPI-main` codebase and mapped reusable architectural patterns (`app/core`, `app/dependencies`, `app/exceptions`, `app/routers`, `app/schemas`, `app/services`, `alembic`) to the assessment requirements.
  - Practiced TDD (Red-Green-Refactor) by generating initial unit tests and MySQL concurrency integration tests before implementing services and routes.
  - Designed InnoDB `SELECT ... FOR UPDATE` transaction handling to prevent race-condition overselling and enforce clean rollbacks.
- **Reflection**: Using AI accelerated scaffolding and edge-case test design (such as Python `bool` being a subclass of `int` and naive vs. UTC datetime handling in MySQL), while keeping architecture and business rules transparent and reviewable.
