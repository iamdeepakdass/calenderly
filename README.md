# Calenderly

A backend application built with **FastAPI, PostgreSQL, SQLAlchemy, and the Google Calendar API** that enables event management and automatic two-way synchronization between a local database and Google Calendar.

## Features

- **Google OAuth 2.0 Authentication:** Securely connect a Google account and manage Calendar API credentials.
- **Event Management:** Create, retrieve, update, and delete calendar events through REST APIs.
- **Two-Way Synchronization:**
  - API-created, updated, and deleted events are reflected in Google Calendar.
  - Changes made directly in Google Calendar are automatically synchronized to PostgreSQL.
- **Automatic Background Synchronization:** A background worker starts with the application and waits 30 seconds after each synchronization attempt before trying again.
- **Recurring Events:** Supports daily, weekly, monthly, and custom recurrence intervals through RRULE.
- **Incremental Synchronization:** Uses Google Calendar sync tokens to fetch changes instead of repeatedly downloading the entire calendar.
- **Duplicate Prevention:** Maps local events to Google Calendar events using their Google event IDs.
- **Soft Deletion:** Deleted events are retained in PostgreSQL with a deletion timestamp.
- **Database Migrations:** Uses Alembic to manage database schema changes.
- **Token Refresh:** Refreshes expired Google OAuth access tokens when a refresh token is available.

## Technology Stack

| Component | Technology |
|---|---|
| Backend Framework | FastAPI |
| Programming Language | Python |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.0 |
| Database Migrations | Alembic |
| Data Validation | Pydantic |
| Authentication | Google OAuth 2.0 |
| Calendar Integration | Google Calendar API |
| Background Processing | Python asyncio |
| ASGI Server | Uvicorn |

## Project Structure

```text
Aesora/
│
├── src/
│   ├── events/
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── router.py
│   │   ├── service.py
│   │   ├── dependencies.py
│   │   └── exceptions.py
│   │
│   ├── google_calendar/
│   │   ├── auth.py
│   │   ├── client.py
│   │   ├── config.py
│   │   ├── models.py
│   │   ├── mapper.py
│   │   ├── exceptions.py
│   │   ├── router.py
│   │   ├── schemas.py
│   │   └── calendar_router.py
│   │
│   ├── sync/
│   │   ├── models.py
│   │   ├── mapper.py
│   │   ├── service.py
│   │   ├── router.py
│   │   ├── dependencies.py
│   │   └── worker.py
│   │
│   ├── config.py
│   ├── database.py
│   └── main.py
│
├── alembic/
│   └── versions/
│
├── .env.example
├── .gitignore
├── alembic.ini
├── requirements.txt
└── README.md
```

## Prerequisites

Make sure the following are installed:

- Python 3.14 (the current local environment uses 3.14.4; other versions have not been verified)
- PostgreSQL
- Google Cloud account
- Google Calendar API enabled in Google Cloud Console

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/iamdeepakdass/calenderly.git
cd calenderly
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Linux/macOS:**

```bash
source .venv/bin/activate
```

**Windows:**

```powershell
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure PostgreSQL

Create a PostgreSQL database and user:

```sql
CREATE USER calendar_user WITH PASSWORD 'your_password';
CREATE DATABASE calendar_sync OWNER calendar_user;
```

Ensure the database user has the necessary schema privileges for migrations.

### 5. Configure Google Cloud OAuth

1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a Google Cloud project.
3. Enable the Google Calendar API.
4. Configure the OAuth consent screen.
5. Create an OAuth client ID.
6. Select **Web application** as the application type.
7. Add the following authorized redirect URI:

```text
http://127.0.0.1:8000/auth/google/callback
```

8. Copy the generated Client ID and Client Secret.

For OAuth applications in Testing mode, add the Google account you intend to use as a test user.

### 6. Configure environment variables

Create a `.env` file in the project root using the example below. The current [.env.example](./.env.example) contains a Python-style `SCOPES` list: omit that block from `.env`. Scopes are defined in [src/google_calendar/config.py](./src/google_calendar/config.py), not loaded from an environment variable.

Example:

```env
DATABASE_URL=postgresql+asyncpg

DEBUG=false

GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/auth/google/callback

SESSION_SECRET=generate_a_secure_random_secret
```

**Important:** Never commit `.env` or expose Google OAuth credentials, access tokens, or refresh tokens in the repository.

### 7. Run database migrations

Apply all migrations:

```bash
alembic upgrade head
```

Check the current migration:

```bash
alembic current
```

### 8. Start the application

```bash
uvicorn src.main:app --host 127.0.0.1 --port 8000
```

For local development with automatic reload:

```bash
uvicorn src.main:app --reload
```

The application will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

## Google Calendar Authentication

Open the following URL in your browser:

```text
http://127.0.0.1:8000/auth/google
```

Complete the Google OAuth consent flow and grant the requested Calendar permissions.

After successful authentication, the application stores the credentials in PostgreSQL and can use them to communicate with Google Calendar.

The application uses the following OAuth scope:

```text
https://www.googleapis.com/auth/calendar.events
```

Use the same hostname throughout the flow (`127.0.0.1` in these examples) so the browser sends the session cookie to the callback. Start authentication in a browser, not Swagger's **Try it out**.

The worker starts before an account is connected, so synchronization failures are logged until OAuth is completed. All `/events` routes currently resolve the Google client dependency, including local read operations; connect Google Calendar before using them.

## API Endpoints

### Event Management

| Method | Endpoint | Description |
|---|---|---|
| POST | `/events` | Create an event |
| GET | `/events` | Retrieve non-deleted local events; `skip=0`, `limit=50` by default (maximum limit: 100) |
| GET | `/events/{event_id}` | Retrieve an event by ID |
| PATCH | `/events/{event_id}` | Update an existing event |
| DELETE | `/events/{event_id}` | Soft-delete an event |

### Synchronization

| Method | Endpoint | Description |
|---|---|---|
| POST | `/sync/google-calendar` | Manually trigger Google Calendar synchronization |

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| GET | `/auth/google` | Initiate Google OAuth |
| GET | `/auth/google/callback` | Handle OAuth callback |

### Google Calendar and Health

| Method | Endpoint | Description |
|---|---|---|
| GET | `/google-calender/events` | Fetch up to 10 upcoming Google events directly, expanding recurring instances |
| GET | `/health` | Return `{"status":"healthy"}`; does not check database or Google connectivity |

The spelling `google-calender` above matches the current route implementation.

Manual synchronization returns `calendar_id`, `processed_events`, and `sync_status`. The processed count includes fetched events that may be skipped (such as recurring instance exceptions), not just inserted or updated rows.

## Example API Request

### Create an Event

**POST** `/events`

```json
{
  "title": "Team Meeting",
  "description": "Weekly project discussion",
  "start_at": "2026-12-15T10:00:00+05:30",
  "end_at": "2026-12-15T11:00:00+05:30",
  "timezone": "Asia/Kolkata",
  "location": "Delhi",
  "recurrence_rules": null
}
```

The API creates the event in Google Calendar and stores its corresponding Google event ID in PostgreSQL.

Start and end timestamps must include a timezone offset, `timezone` must be a valid IANA timezone, and the end must be later than the start. PATCH accepts only the fields to change; `title`, `start_at`, `end_at`, and `timezone` cannot explicitly be null.

### Create a Recurring Event

**POST** `/events`

```json
{
  "title": "Weekly Team Meeting",
  "description": "Weekly project discussion",
  "start_at": "2026-12-15T10:00:00+05:30",
  "end_at": "2026-12-15T11:00:00+05:30",
  "timezone": "Asia/Kolkata",
  "location": "Delhi",
  "recurrence_rules": [
    "RRULE:FREQ=WEEKLY;COUNT=10"
  ]
}
```

Google Calendar supports recurrence rules using the RFC 5545 RRULE format.

Examples:

```text
RRULE:FREQ=DAILY
RRULE:FREQ=WEEKLY
RRULE:FREQ=MONTHLY
RRULE:FREQ=DAILY;INTERVAL=3
RRULE:FREQ=WEEKLY;COUNT=10
```

## Architecture and Synchronization

### 1. API to Google Calendar

When an event is created through the REST API:

1. FastAPI validates the incoming request using Pydantic.
2. The event mapper converts the application schema into a Google Calendar event resource.
3. The Google Calendar API creates the event.
4. The returned Google event ID is stored in PostgreSQL.
5. The API returns the persisted event.

For updates, the application uses Google's PATCH operation to update only the supplied fields.

For deletions, the application deletes the corresponding Google Calendar event and marks the local database record as deleted.

### 2. Google Calendar to PostgreSQL

A background worker runs as part of the FastAPI application lifecycle.

It periodically:

1. Retrieves the saved synchronization state.
2. Calls Google Calendar's Events List API.
3. Uses the stored `syncToken` for incremental synchronization.
4. Retrieves changed, created, and deleted events.
5. Maps Google event resources into local database records.
6. Inserts or updates records using the Google event ID.
7. Stores the next synchronization token.

The worker waits 30 seconds after each completed or failed attempt. The interval between starts therefore also includes the time taken by the sync itself. This is currently hard-coded as `POLL_INTERVAL` in [src/sync/worker.py](./src/sync/worker.py).

### 3. Incremental Synchronization

Google Calendar sync tokens help avoid fetching the complete calendar during every synchronization cycle.

When a stored sync token becomes invalid, Google Calendar may return HTTP 410 Gone.

The application handles this condition by clearing the invalid token and performing a full synchronization to establish a new checkpoint.

### 4. Duplicate Prevention

Each synchronized event maintains a mapping between:

- Local PostgreSQL UUID
- Google Calendar event ID
- Calendar ID

Before inserting a Google event, the synchronization service checks whether a matching record already exists.

This allows the same event to be updated instead of inserted again.

### 5. Synchronization State

The `sync_state` table stores information such as:

- Calendar ID
- Synchronization token
- Webhook channel ID
- Resource ID
- Channel expiration
- Last synchronization timestamp
- Synchronization status
- Last synchronization error

This allows synchronization progress to survive application restarts.

Webhook-related columns are reserved for future use; no webhook registration or notification endpoint is implemented.

## Database Models

The application maintains three primary database models:

### Event

Stores event information, including:

- Local UUID
- Google Calendar event ID
- Calendar ID
- Title and description
- Start and end timestamps
- Timezone
- Location
- Recurrence rules
- Google event metadata
- Creation and modification timestamps
- Soft-deletion timestamp

### GoogleCredentials

Stores OAuth credentials required to communicate with Google Calendar, including access tokens, refresh tokens, expiry information, and granted scopes.

### SyncState

Stores synchronization checkpoints and state information for the connected calendar.

## Assumptions and Limitations

- The current implementation supports one connected Google account.
- This is a local-development application, not a multi-user authenticated API: event routes have no per-user access control. OAuth currently permits HTTP and session cookies are configured with `https_only=False`.
- The primary Google Calendar (`primary`) is used.
- Google Calendar changes are detected through periodic polling, with an expected delay of approximately 30 seconds under normal conditions.
- Recurring series are stored using their master event representation.
- Individual recurring occurrence exceptions and modifications are not fully represented in the local database.
- Imported all-day dates are converted to midnight datetimes (UTC when no timezone is supplied); the model does not preserve a separate all-day flag.
- The background polling worker is intended to run in a single application process. Multiple application workers or instances require additional coordination or distributed locking.
- Manual synchronization can overlap the background worker; there is currently no lock to serialize those runs.
- Google Calendar and PostgreSQL do not share a distributed transaction. Failures between remote operations and database commits can temporarily leave the two systems inconsistent; reconciliation and retry mechanisms would improve production resilience.
- The implementation uses soft deletion to preserve local event records.

## Development

Run code quality checks:

```bash
ruff check src/
```

Run database migrations:

```bash
alembic upgrade head
```

Inspect the current migration:

```bash
alembic current
```

## Future Improvements

- Implement Google Calendar push notifications using webhooks.
- Add distributed locking for multi-instance deployments.
- Introduce a transactional outbox and retry mechanism for reliable cross-system operations.
- Support individual recurring event instances and exceptions.
- Add comprehensive automated integration and failure-recovery tests.
- Add synchronization metrics and monitoring.

## Project Context

This project was developed as a backend engineering technical assignment. No license file is currently included.
