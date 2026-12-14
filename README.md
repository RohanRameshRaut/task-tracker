# Task Tracker

A full-stack task management web application built with **FastAPI + SQLite** on the backend and **React + TypeScript (Vite)** on the frontend.

## Quick Start (One-Command Run)

Run the startup script from the project root:

```bash
./start.sh        # Linux / macOS (run `chmod +x start.sh` once first)
./start.bat       # Windows PowerShell (or double-click start.bat)
```

Once running, the browser opens automatically to:

* **Web App:** http://localhost:5173
* **Interactive API Docs (Swagger):** http://127.0.0.1:8000/docs

**How to stop the servers:**
* **Windows:** Close the two terminal windows (`Task Tracker API` and `Task Tracker UI`) or press `Ctrl+C` in each.
* **Linux / macOS:** Press `Ctrl+C` in the terminal where `./start.sh` is running (the script traps exit signals and stops both servers cleanly).

### Prerequisites & What the Startup Scripts Do

* **Runtime requirements:** **Python 3.10+** and **Node.js 18+** (with `npm`). If either is missing, `start.bat` attempts to install them automatically via `winget` on Windows, and `./start.sh` attempts to install them via Homebrew on macOS (or prints package-manager commands on Linux, without running `sudo`).
* **Automatic environment setup:** The scripts find a working Python, create `backend/.venv` if missing (rebuilding it if an earlier run left it broken), install backend dependencies from `backend/requirements.txt`, install frontend packages in `frontend/node_modules` if missing, then start both the FastAPI server (`port 8000`) and the Vite dev server (`port 5173`).
  * `./start.sh` caches the backend install with a checksum of `requirements.txt` and skips `pip` when nothing changed. `start.bat` runs `pip` on every launch, which is quick when everything is already installed.
* **Persistence:** The SQLite schema is created automatically when the API starts. Tasks are stored on disk in `backend/tasks.db` (configurable via the `TASK_DB_PATH` environment variable) so data survives server restarts.

## Running Automated Tests

Backend tests use `pytest` against an isolated temporary test database, so your local `backend/tasks.db` is never modified. They cover CRUD, validation rejections, filtering, sorting (priority ranking and missing due dates), and persistence across an app restart on the same database file.

**If you already ran `start.bat` or `./start.sh`** (which already created `backend/.venv` and installed dependencies):

```bash
cd backend
.venv\Scripts\python.exe -m pytest      # Windows (no activation needed)
.venv/bin/python -m pytest              # Linux / macOS
```

**On a fresh machine without running the startup script first:**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate               # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

## Architecture & Request Flow

```text
backend/app/schemas.py      Pydantic v2 models and all validation rules (camelCase JSON)
backend/app/repository.py   Parameterized SQL queries + DB CHECK constraints
backend/app/main.py         FastAPI routes + uniform JSON error handlers
backend/tests/              pytest + FastAPI TestClient
frontend/src/api.ts         Typed HTTP client (single source of truth for API URLs)
frontend/src/App.tsx        Filter/sort state, task list synchronization, modal triggers
frontend/src/dates.ts       Due-date labels ("Overdue by 3 days", "Due today")
frontend/src/components/    TaskCard (quick status switcher, due badges), TaskForm (create/edit)
```

**End-to-End Request Flow:**

1. The user interacts with the React UI (e.g., creates a task, changes filter/sort, or clicks a status button).
2. `frontend/src/api.ts` sends a JSON request to `/api/tasks`, which Vite proxies to FastAPI (`http://127.0.0.1:8000`).
3. `schemas.py` validates field types, string lengths, enums, and calendar dates before any database write occurs.
4. `repository.py` executes parameterized SQLite queries for filtering, sorting, and server-side timestamps (`createdAt`, `updatedAt`).
5. FastAPI returns camelCase JSON (or a structured error response), and the UI re-fetches the list from the server so what you see always matches the database.

## API Reference

### Endpoints Overview

| Method | Endpoint | Description | Status Codes |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/tasks?status=&sortBy=&order=&limit=50&offset=0` | Authenticated, paginated task list with optional filtering and sorting; returns `items`, `total`, `limit`, `offset` | `200`, `400`, `401`, `422` |
| `POST` | `/api/tasks` | Create a new task | `201`, `422` |
| `GET` | `/api/tasks/{id}` | Retrieve a single task by ID | `200`, `404` |
| `PATCH` | `/api/tasks/{id}` | Partially update a task (`null` clears optional `description` or `dueDate`) | `200`, `400`, `404`, `422` |
| `DELETE` | `/api/tasks/{id}` | Delete a task by ID | `204`, `404` |

Without `order`, `dueDate` sorts soonest first and `priority` sorts highest first. Without `sortBy`, tasks are returned newest first. `limit` defaults to 50 and is capped at 100; `offset` defaults to 0.

### Task Fields

| Field | Rules |
| :--- | :--- |
| `id` | Server-generated integer |
| `title` | Required; trimmed, then 1-100 characters |
| `description` | Optional; max 500 characters (blank becomes `null`) |
| `status` | `todo` (default), `in_progress`, `done` |
| `priority` | `low`, `medium` (default), `high` |
| `dueDate` | Optional; `YYYY-MM-DD` and a real calendar date |
| `createdAt` / `updatedAt` | Server-generated UTC ISO-8601 timestamps |

### Example Requests & Responses

#### 1. Create a Task — `POST /api/tasks`

**Request:**

```json
{
  "title": "Verify morning milk procurement logs",
  "description": "Cross-check fat and SNF readings before finalizing daily rates",
  "status": "in_progress",
  "priority": "high",
  "dueDate": "2026-12-15"
}
```

**Response (`201 Created`):**

```json
{
  "id": 1,
  "title": "Verify morning milk procurement logs",
  "description": "Cross-check fat and SNF readings before finalizing daily rates",
  "status": "in_progress",
  "priority": "high",
  "dueDate": "2026-12-15",
  "createdAt": "2026-12-14T13:00:00.482913+00:00",
  "updatedAt": "2026-12-14T13:00:00.482913+00:00"
}
```

#### 2. List Filtered & Sorted Tasks — `GET /api/tasks?status=in_progress&sortBy=priority&order=desc`

**Response (`200 OK`):**

```json
[
  {
    "id": 1,
    "title": "Verify morning milk procurement logs",
    "description": "Cross-check fat and SNF readings before finalizing daily rates",
    "status": "in_progress",
    "priority": "high",
    "dueDate": "2026-12-15",
    "createdAt": "2026-12-14T13:00:00.482913+00:00",
    "updatedAt": "2026-12-14T13:00:00.482913+00:00"
  }
]
```

#### 3. Quick Status or Field Update — `PATCH /api/tasks/1`

**Request:**

```json
{
  "status": "done"
}
```

**Response (`200 OK`):**

```json
{
  "id": 1,
  "title": "Verify morning milk procurement logs",
  "description": "Cross-check fat and SNF readings before finalizing daily rates",
  "status": "done",
  "priority": "high",
  "dueDate": "2026-12-15",
  "createdAt": "2026-12-14T13:00:00.482913+00:00",
  "updatedAt": "2026-12-14T13:05:12.107364+00:00"
}
```

### Error Cases & Format

All API errors return a consistent JSON structure. For example, `POST /api/tasks` with `{"title": "   "}` returns `422`:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "details": [
      {
        "field": "title",
        "message": "title must not be empty"
      }
    ]
  }
}
```

Errors that are not body validation (400, 404, 500) have no `details`, for example:

```json
{ "error": { "code": "http_error", "message": "Task 999 not found" } }
```

| Status | `code` | When |
| :--- | :--- | :--- |
| `400 Bad Request` | `http_error` | Invalid query parameters (e.g., `status=unknown` or invalid `sortBy`/`order`) or an empty `PATCH` payload |
| `404 Not Found` | `http_error` | Task ID does not exist on `GET`, `PATCH` or `DELETE /api/tasks/{id}` |
| `422 Unprocessable Entity` | `validation_error` | Body fails validation: blank/whitespace-only `title`, `title` > 100 chars, `description` > 500 chars, invalid `status`/`priority`, unknown fields, or a non-existent date like `2026-02-30` |
| `500 Internal Server Error` | `internal_error` | Unexpected server or database failure (logged server-side, details not returned) |

## Design Decisions & Trade-Offs

1. **Explicit Priority Ranking (`CASE` expression):** Sorting by `priority` maps `high = 3`, `medium = 2`, and `low = 1` in SQL rather than sorting alphabetically (`high`, `low`, `medium`), defaulting to highest priority first.
2. **Deterministic Due-Date Ordering:** Tasks without a `dueDate` (`NULL`) always sort at the bottom regardless of ascending or descending direction (`due_date IS NULL` as the primary sort key), and ties break consistently by `id`.
3. **`PATCH` Instead of `PUT` for Updates:** Quick one-tap status changes send only `{"status": "..."}`, avoiding accidental overwrites of `title`, `description`, or `dueDate` and keeping network payloads minimal.
4. **Centralized Validation + Database Constraints:** Pydantic validates and trims input at the API boundary (rejecting whitespace-only titles and invalid calendar dates), while SQLite `CHECK` constraints act as a second line of defense.
5. **Server-Managed UTC Timestamps:** `createdAt` and `updatedAt` are generated exclusively by the server in UTC ISO-8601 format; `updatedAt` refreshes on every modification while `createdAt` remains immutable.
6. **Repository Pattern & Vite Dev Proxy:** Isolating SQL in `repository.py` makes migrating from SQLite to PostgreSQL a single-module change, while Vite's `/api` proxy eliminates CORS friction during local development.
7. **Re-fetch After Every Change (No Optimistic Updates):** After a create, edit, status switch or delete, the UI reloads the list with the current filter and sort. This keeps ordering and filtering correct (a task moved to `done` disappears from a "To do" filter) at the cost of one extra request.

## Troubleshooting

| Symptom | Cause and fix |
| :--- | :--- |
| "Request failed (500)" when saving a task | The backend isn't running. Check the `Task Tracker API` window for an error and confirm http://127.0.0.1:8000/docs loads. |
| "Python was not found; run without arguments to install from the Microsoft Store" | That is Windows' placeholder shortcut, not Python. Install Python from python.org (tick **Add python.exe to PATH**) or let `start.bat` install it. To remove the shortcut: Settings > Apps > Advanced app settings > App execution aliases. |
| `start.bat` repeatedly tries to install Python | Python is installed but not on `PATH`. Use the latest `start.bat`, which also checks the default install folders. |
| "Could not create a virtual environment" on Debian/Ubuntu | Run `sudo apt install python3-venv`, then start again. |
| Port 8000 or 5173 already in use | Close whatever is using it, or change the port in the start script and in `frontend/vite.config.ts`. |
| Want a clean slate | Delete `backend/.venv`, `frontend/node_modules` and `backend/tasks.db`, then run the start script again. |

## Assumptions & Limitations

- The current application uses SQLite and is designed for a single backend instance with persistent storage.
- Account registration is available, but public production use still needs email verification, password reset, rate limiting, abuse monitoring and a cookie-based session option.
- Backend and frontend tests run separately; browser-level end-to-end coverage is not yet included.

## Version 2: Authentication, Pagination & Deployment

The `improve/security-pagination-tests-deploy` branch adds:

- **Accounts:** email/password registration and login. Passwords are salted and hashed with PBKDF2-HMAC-SHA256; API access uses signed, expiring bearer tokens.
- **Per-user task isolation:** every task query, update and delete is scoped by the authenticated user's ID. A user cannot access another user's task by guessing its ID.
- **Legacy data migration:** tasks created by the previous unauthenticated version are preserved and transferred to the first account registered after the upgrade.
- **Pagination:** `GET /api/tasks?limit=25&offset=0` returns `items`, `total`, `limit`, and `offset`. The maximum page size is 100.
- **Indexes:** composite indexes support user-scoped newest-first lists and status/date filtering.
- **Frontend tests:** Vitest tests the due-date labels. Backend tests cover authentication, task ownership and pagination.
- **Deployment:** Docker Compose builds a FastAPI service and an Nginx-served React frontend. SQLite data persists in a named Docker volume.

### Run version 2 locally

Backend:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend (another terminal):
```bash
cd frontend
npm install
npm run dev
npm test
```

The UI starts at `http://localhost:5173`. Register an account to begin. API docs remain at `http://127.0.0.1:8000/docs`.

### Run with Docker

```bash
cp .env.example .env
# Replace TASK_SECRET_KEY with a long random secret before deployment.
docker compose up --build -d
```

Open `http://localhost:8080`. Keep the `.env` file private and configure HTTPS at your reverse proxy before exposing the service publicly.

### Tests

```bash
cd backend
.venv/bin/python -m pytest
.venv/bin/python -m pytest -m slow -s
```

```bash
cd frontend
npm install
npm test
npm run build
```

### Security and deployment notes

- The frontend keeps the access token in `sessionStorage`, so it is cleared when the browser tab session ends. As with any browser-stored bearer token, an XSS vulnerability could expose it; add a strict Content Security Policy and consider an HttpOnly, Secure, SameSite cookie-based session for a public production deployment.
- Registration is open. Add email verification, password reset, rate limiting, abuse monitoring and account deletion before operating a public service.
- Set a unique `TASK_SECRET_KEY` and correct `CORS_ORIGINS`; never deploy with the development fallback secret.
- **Database support:** this branch is production-containerized with persistent SQLite, but does not yet include a PostgreSQL driver/adapter or Alembic migrations. PostgreSQL migration remains a follow-up before multi-instance/high-write deployment. Do not set a PostgreSQL `DATABASE_URL`; the current backend deliberately rejects it rather than silently misbehaving.
- The 10,000-task test remains an opt-in integration benchmark. Run it with `pytest -m slow -s`; timings depend on hardware and are not treated as universal performance guarantees.

### Dashboard and authentication UX

- The dashboard summary shows total, done, pending, in-progress and to-do counts, plus an overall completion bar. Counts are calculated for the signed-in user's complete task list, not just the current page.
- Search is debounced and cancels stale page requests; pagination uses the total returned for the active search/filter combination.
- Registration validates email format and requires a password of 8–128 characters containing at least one letter and one number. The API enforces the same registration rules.
- Login validates the email format and accepts the existing account password without applying the new-registration complexity rule.
