# SmartSeat | Ticket Booking System

SmartSeat is a full-stack event ticket booking application built with React, Flask and PostgreSQL. It demonstrates concurrent booking protection, temporary seat reservations, simulated payments and role-based administration.

## Features

- User registration and login with hashed passwords and signed sessions
- Event discovery and interactive seat selection
- Seat availability refreshed every 3 seconds
- Two-minute seat reservation with countdown and automatic expiry
- Double-booking prevention with PostgreSQL row locks and unique constraints
- Simulated payment success and decline flows
- Personal booking history and payment references
- Role-protected admin dashboard, occupancy metrics and event creation

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, CSS |
| Backend | Python, Flask, REST APIs |
| Database | PostgreSQL, SQLAlchemy |
| Migrations | Flask-Migrate, Alembic |
| Authentication | Flask sessions, Werkzeug password hashing |

## Architecture

```text
React frontend → Flask REST API → PostgreSQL
                    ├── Authentication
                    ├── Seat reservations and bookings
                    ├── Simulated payments
                    └── Admin dashboard
```
## Project Screenshots

### Home Page
![Home Page](screenshots/home.png)

### Seat Selection
![Seat Selection](screenshots/Seat-Selection.png)

### My Bookings
![My Bookings](screenshots/My-Bookings.png)

### Admin Dashboard
![Admin Dashboard](screenshots/Admin-Dashboard.png)


## Local Setup (Windows PowerShell)

Prerequisites: Python 3.12, Node.js 24, Git and PostgreSQL.

1. Clone the repository.

```powershell
git clone https://github.com/Chaitu-07/SmartSeat.git
cd SmartSeat
```

2. Start PostgreSQL and create a dedicated database role and database using `psql` as a PostgreSQL administrator. Execute each command separately:

```sql
CREATE ROLE smartseat_app LOGIN;
\password smartseat_app
CREATE DATABASE smartseat OWNER smartseat_app;
```

3. Set up the backend.

```powershell
cd Backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Update `.env` with your own database password and the generated secret key. Never commit this file.

```powershell
.\.venv\Scripts\python.exe -m flask --app app db upgrade
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\python.exe -m flask --app app run --port 5001
```

4. Open a second terminal from the SmartSeat root and run:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Register a new customer account to explore the booking flow. An admin can be configured locally by promoting a dedicated test account in PostgreSQL.

## Concurrency and Checkout Testing

With Flask running, execute this command from the Backend directory:

```powershell
.\.venv\Scripts\python.exe test_checkout.py
```

The local test launches two authenticated clients attempting to reserve the same available seat. Verified results:

- Reservation: one HTTP 200 and one HTTP 409
- Simulated payment decline: HTTP 402, no booking created
- Booking: one HTTP 201 and one HTTP 409
- Exactly one confirmed booking and linked mock payment

The test creates fictional users and demo bookings. Run it only against a local test database.

## Notes

This is a portfolio demonstration. Payments are simulated; no real money or payment credentials are collected. The project is intended for local development and has not been hardened for production deployment.