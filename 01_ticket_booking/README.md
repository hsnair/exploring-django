# Event Ticket Booking API

## Problem Statement

You are given an existing Django + Django REST Framework (DRF) backend for an **Event Ticket Booking** service backed by SQLite. Several endpoints have defects that cause part of the automated test suite to fail.

Your task is to inspect the codebase, identify and fix all issues so that the API adheres to the specification below, and make all 10 automated tests pass without modifying `bookings/tests.py`.

---

## Data Models

### `Event`
| Field | Type | Notes |
| --- | --- | --- |
| `id` | AutoField | Primary key (read-only) |
| `title` | CharField(200) | Name of the event |
| `description` | TextField | Optional description (default `""`) |
| `venue` | CharField(200) | Event venue |
| `event_date` | DateTimeField | Scheduled date and time (ISO-8601) |
| `total_seats` | PositiveIntegerField | Total capacity of the event |
| `available_seats` | PositiveIntegerField | Remaining seats available for booking (defaults to `total_seats` when omitted on creation) |
| `ticket_price` | DecimalField(8, 2) | Price per ticket |
| `created_at` | DateTimeField | Creation timestamp (read-only) |

### `Booking`
| Field | Type | Notes |
| --- | --- | --- |
| `id` | AutoField | Primary key (read-only) |
| `event` | ForeignKey(`Event`) | Target event ID |
| `customer_name` | CharField(150) | Name of the attendee |
| `customer_email` | EmailField | Email address of the attendee |
| `quantity` | IntegerField | Number of tickets booked (must be > 0) |
| `total_price` | DecimalField(10, 2) | Calculated as `event.ticket_price * quantity` (read-only) |
| `created_at` | DateTimeField | Creation timestamp (read-only) |

---

## API Endpoint Specifications

All endpoints are served under `/api/`.

### 1. List Events
- **Endpoint:** `GET /api/events/`
- **Success Response:** `200 OK`
- **Response Body:** JSON array of all events ordered by `event_date`.

### 2. Create Event
- **Endpoint:** `POST /api/events/`
- **Request Body:**
  ```json
  {
    "title": "PyCon Workshop",
    "description": "Hands-on Django REST API session",
    "venue": "Hall B",
    "event_date": "2026-12-15T14:00:00Z",
    "total_seats": 100,
    "ticket_price": "49.99"
  }
  ```
- **Behavior:** If `available_seats` is omitted, it defaults to `total_seats`.
- **Success Response:** `201 Created` with the created event JSON.
- **Error Response:** `400 Bad Request` on invalid input.

### 3. Retrieve Event Details
- **Endpoint:** `GET /api/events/<id>/`
- **Success Response:** `200 OK` with the event JSON.
- **Error Response:** `404 Not Found` if no event exists with the given `id`.

### 4. List Bookings
- **Endpoint:** `GET /api/bookings/`
- **Optional Query Parameter:** `event_id` — filters bookings to a specific event.
- **Success Response:** `200 OK`
- **Response Body:** JSON array of bookings (including `event_title` and `total_price`).

### 5. Create Booking
- **Endpoint:** `POST /api/bookings/`
- **Request Body:**
  ```json
  {
    "event": 1,
    "customer_name": "Alice Smith",
    "customer_email": "alice@example.com",
    "quantity": 2
  }
  ```
- **Business Rules & Validation:**
  1. `quantity` must be strictly greater than `0` (`quantity > 0`); otherwise return `400 Bad Request`.
  2. `quantity` must not exceed the event's current `available_seats`; otherwise return `400 Bad Request`.
  3. A given `customer_email` may only book a specific `event` once. Duplicate bookings for the same email and event must be rejected with `400 Bad Request`.
  4. On a valid booking:
     - `total_price` is computed as `event.ticket_price * quantity`.
     - The event's `available_seats` is decremented by `quantity` and persisted to the database.
     - Return `201 Created` with the created booking JSON.

---

## Setup & Running Tests

From inside `01_ticket_booking/`:

```bash
# Run migrations
python manage.py migrate

# Run the test suite
python manage.py test
```

> If using the repository virtual environment from `01_ticket_booking/`:
> - Windows (PowerShell): `..\.venv\Scripts\python.exe manage.py test`
> - macOS / Linux: `../.venv/bin/python manage.py test`
