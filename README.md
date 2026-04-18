# Airline Management System API

A RESTful backend API built with Django REST Framework for managing airlines, flights, and passenger reservations.

---

## Overview

This project is a RESTful backend API that covers the full lifecycle of airline operations — from registering aircraft to booking passenger seats — while enforcing scheduling rules and capacity constraints at the API level.

---

## Installation & Setup

### 1. Create and Activate Virtual Environment

```bash
# macOS/Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Apply Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Run the Development Server

```bash
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/`.

---

## How It Works

### Flight Scheduling & Conflict Detection

Flights are tied to specific aircraft, and the system prevents scheduling conflicts at the serializer level. When creating or updating a flight, the API validates that:

- Arrival time is always after departure time.
- The new flight doesn't overlap with any existing flight on the same aircraft.
- There is at least a **1-hour buffer** between consecutive flights on the same aircraft (for turnaround time).

Any violation returns a `400 Bad Request` with a descriptive error message.

### Seat Occupancy & Overbooking Prevention

Each aircraft has a defined passenger capacity. When a reservation is created, the system counts the active reservations for that flight (only those with `status: true`) and rejects the booking if the flight is already full.

### Automatic Reservation Codes

Every reservation gets a unique **7-character alphanumeric code** (uppercase letters and digits) generated automatically on creation. The code is checked recursively against the database to guarantee uniqueness — passengers don't need to supply one.

### Confirmation Emails

When a new reservation is successfully created, the system sends a confirmation email to the passenger. In the development environment, Django's Console Email Backend is used, so emails are printed directly to the terminal. This avoids the need for SMTP credentials during local development.

---

## API Endpoints

All endpoints return data in JSON format.

### Airplanes

| Method | Endpoint | Description |
|:---|:---|:---|
| **GET** | `/airplanes/` | List all aircraft. |
| **GET** | `/airplanes/{id}/` | Get details of a specific aircraft. |
| **GET** | `/airplanes/{id}/flights/` | List all flights for a specific aircraft. |
| **POST** | `/airplanes/` | Register a new aircraft. |
| **PATCH** | `/airplanes/{id}/` | Update aircraft details. |
| **DELETE** | `/airplanes/{id}/` | Remove an aircraft. |

---

### Flights

Supports conflict detection and advanced filtering.

| Method | Endpoint | Description |
|:---|:---|:---|
| **GET** | `/flights/` | List all flights. Supports filtering by location and date. |
| **GET** | `/flights/{id}/` | Get details of a specific flight. |
| **GET** | `/flights/{id}/reservations/` | List all reservations for a flight. |
| **POST** | `/flights/` | Create a new flight (conflict check applied). |
| **PATCH** | `/flights/{id}/` | Update a flight. |
| **DELETE** | `/flights/{id}/` | Delete a flight. |

#### Filtering

The `/flights/` endpoint supports query parameter filtering via `django-filter`:

| Parameter | Type | Description | Example |
| :--- | :--- | :--- | :--- |
| `departure__icontains` | `String` | Case-insensitive search for departure location. | `Esenboga` |
| `destination__icontains` | `String` | Case-insensitive search for destination. | `Istanbul` |
| `departure_time__date` | `Date` | Flights departing on a specific day (**YYYY-MM-DD**). | `2026-03-01` |
| `departure_time__gte` | `DateTime` | Flights departing on or after a given time (ISO 8601). | `2026-03-01T10:00:00Z` |
| `departure_time__lte` | `DateTime` | Flights departing on or before a given time (ISO 8601). | `2026-03-01T18:00:00Z` |
| `arrival_time__date` | `Date` | Flights arriving on a specific day (**YYYY-MM-DD**). | `2026-03-01` |
| `arrival_time__gte` | `DateTime` | Flights arriving on or after a given time (ISO 8601). | `2026-03-01T12:00:00Z` |
| `arrival_time__lte` | `DateTime` | Flights arriving on or before a given time (ISO 8601). | `2026-03-01T23:00:00Z` |

> Use `__date` for day-level matching (ignores time). Use `__gte`/`__lte` for precise time-range queries. Filters can be combined freely.

```bash
# Filter by departure location
GET http://127.0.0.1:8000/flights/?departure__icontains=Esenboga

# Filter by departure date
GET http://127.0.0.1:8000/flights/?departure_time__date=2026-03-01

# Combine filters
GET http://127.0.0.1:8000/flights/?departure__icontains=Esenboga&departure_time__date=2026-03-01
```

---

### Reservations

Includes occupancy checks, automatic code generation, and email confirmation.

| Method | Endpoint | Description |
|:---|:---|:---|
| **GET** | `/reservations/` | List all reservations. |
| **GET** | `/reservations/{id}/` | Get details of a specific reservation. |
| **POST** | `/reservations/` | Create a reservation (occupancy check + confirmation email). |
| **PATCH** | `/reservations/{id}/` | Update a reservation. |

---

## Testing with Postman

A pre-configured Postman collection is included at the root of the project (`airline_management_system_api.postman_collection.json`). It covers all endpoints across three folders: `Airplane API`, `Flight API`, and `Reservation API`.

**To get started:**

1. Open Postman and click **Import** in the Collections tab.
2. Drag and drop the JSON file into Postman.
3. Make sure the dev server is running (`python manage.py runserver`).
4. Start by creating an airplane, then a flight, then a reservation.
5. To explore filtering, open the "Filter Flights" request and toggle parameters in the **Params** tab.

---
