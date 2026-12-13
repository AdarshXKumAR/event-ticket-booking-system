# Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **FastAPI**, **SQLAlchemy 2.0**, **Alembic**, **MySQL (InnoDB)**, **React**, and **Tailwind CSS**, following **Test-Driven Development (Red-Green-Refactor)** and clean layered architecture.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI 0.116, SQLAlchemy 2.0, Alembic, PyMySQL |
| Database | MySQL 8.0 (InnoDB engine) |
| Auth & Security | JWT (`python-jose`), `bcrypt` via `passlib`, Pydantic v2 |
| Frontend | React 18, Vite 6, Tailwind CSS 3, React Router 6, Lucide Icons |
| Testing | `pytest`, FastAPI `TestClient`, Vitest, React Testing Library |

---

## Project Structure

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
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   │   ├── unit/
│   │   └── integration/
│   ├── create_admin.py            # Helper script to create/promote an ADMIN account
│   ├── .env.example
│   ├── alembic.ini
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.js          # Fetch wrapper & API endpoints
│   │   ├── context/AuthContext.jsx
│   │   ├── components/            # Navbar, BookModal, EventFormModal, AddSeatsModal
│   │   ├── pages/                 # LoginPage, RegisterPage, EventsDashboardPage, MyBookingsPage
│   │   ├── test/App.test.jsx
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
├── docs/
│   └── screenshots/               # Application screenshots
├── prompts/                       # AI conversation history and share links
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

### 1. Backend Setup
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `backend/.env.example` to `backend/.env` and set your MySQL credentials:
```env
DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/event_booking_db
TEST_DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/event_booking_test_db
SECRET_KEY=replace-with-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Create the MySQL databases and run migrations:
```sql
CREATE DATABASE IF NOT EXISTS event_booking_db;
CREATE DATABASE IF NOT EXISTS event_booking_test_db;
```
```powershell
.\venv\Scripts\alembic.exe upgrade head
```

(Optional) Create an Admin user to test Admin UI actions:
```powershell
.\venv\Scripts\python.exe create_admin.py --name "Admin User" --email "admin@example.com" --password "AdminPass123!"
```

Start the FastAPI backend:
```powershell
.\venv\Scripts\uvicorn.exe app.main:app --reload
```
API docs (Swagger UI): `http://127.0.0.1:8000/docs`

### 2. Frontend Setup

Open a new terminal from the project root and run:

```powershell
cd frontend
npm install
npm run dev
```
Open the React app at `http://localhost:5173`.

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

## Test Report

### Backend (`pytest`)
```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -v
```
- **Observed Result**: **50 passed** (38 unit tests + 12 MySQL InnoDB integration & concurrency tests in `15.36s`).

### Frontend (`vitest` + Vite production build)
```powershell
cd frontend
npm test
npm run build
```
- **Observed Result**: **3 passed** (`src/test/App.test.jsx`), production bundle built successfully in 3.57s (`dist/`).

---

## Screenshots

### 1. Login Page
![Login Page](docs/screenshots/01-login.png)

### 2. User Registration
![User Registration](docs/screenshots/02-register.png)

### 3. Events Dashboard
![Events Dashboard](docs/screenshots/03-events-dashboard.png)

### 4. Ticket Booking
![Ticket Booking Modal](docs/screenshots/04-booking-modal.png)

### 5. My Bookings
![My Bookings](docs/screenshots/05-my-bookings.png)

### 6. Admin Dashboard
![Admin Dashboard](docs/screenshots/06-admin-dashboard.png)

### 7. Create Event
![Create Event](docs/screenshots/07-create-event.png)

### 8. Edit Event
![Edit Event](docs/screenshots/08-edit-event.png)

### 9. Add Seats
![Add Seats](docs/screenshots/09-add-seats.png)

### 10. API Documentation (Swagger UI)
![API Documentation](docs/screenshots/10-api-documentation.png)

---

## My AI Usage

### AI Tools Used

- Google Antigravity
- ChatGPT

### How They Were Used

**Google Antigravity**

- Reviewed architectural patterns from my previous FastAPI project and mapped them to the assessment requirements.
- Assisted with backend and frontend implementation using FastAPI, MySQL, React and Tailwind CSS.
- Assisted with the TDD workflow, unit tests, integration tests and concurrency testing.
- Designed InnoDB transaction handling using `SELECT ... FOR UPDATE` to prevent ticket overselling and ensure consistent rollbacks.
- Assisted with frontend component testing and technical documentation.

**ChatGPT**

- Helped understand the assessment requirements and formulate a structured development strategy.
- Assisted with technology selection, architectural planning and understanding TDD practices.
- Provided guidance on testing, documentation, GitHub and assessment submission requirements.

### Reflection

Using AI accelerated development, helped identify edge cases and improved my understanding of backend architecture, database transactions, concurrency handling and testing practices. It also helped me understand the importance of reviewing and validating AI-generated implementations rather than relying on them blindly.

### AI Conversation History

- [Google Antigravity Conversation](prompts/antigravity_transcript_full.jsonl)
- [ChatGPT Assessment Strategy](https://chatgpt.com/share/6b1e9fe4-22f0-83ec-acc4-09746151944a)
- [ChatGPT Submission Guidance](https://chatgpt.com/share/6b1ea7cb-76a8-83e8-b2b8-696dc96fad93)