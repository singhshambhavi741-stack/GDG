# GDG on Campus GHRCEM — Backend

FastAPI + SQLite backend for the GDG on Campus GHRCEM website. It handles student membership registrations and core team applications, validates all submissions server-side, stores records in SQLite via SQLAlchemy, provides key-protected admin endpoints, and serves the static frontend from `GDG_on_Campus_GHRCEM/` under a single origin.

## Tech Stack

- **FastAPI** (`backend/main.py`)
- **SQLAlchemy 2.x** + **SQLite** (`backend/database.py`, `backend/models.py`)
- **Pydantic v2** + **email-validator** (`backend/schemas.py`)
- **Pytest** + **HTTPX** (`backend/tests/test_api.py`)

## Setup

Run commands from the repository root (`GDG/`):

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r backend/requirements.txt
```

### Environment Variables

Create a `.env` file at the repository root or inside `backend/` (both `.env` and `*.db` are ignored by `.gitignore`):

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `ADMIN_API_KEY` | For admin endpoints | *(unset)* | Secret key required in the `X-API-Key` header for `/api/admin/*`. Access is denied if unset or empty. |
| `DATABASE_URL` | No | `sqlite:///.../backend/gdg_ghrcem.db` | SQLAlchemy database connection URL. |

Example `.env`:

```env
ADMIN_API_KEY=change-this-to-a-strong-random-secret
```

## Run the Server

```powershell
uvicorn backend.main:app --reload
```

Or specify host/port explicitly:

```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Once running, open `http://127.0.0.1:8000` in your browser. Both the website and the `/api/*` endpoints are served from the same origin.

## Run Tests

```powershell
pytest -v backend/tests/test_api.py
```

The test suite uses an isolated temporary SQLite database per test (`tmp_path`) and tests valid submissions, duplicate email handling, input validation, and admin API key protection.

## API Details

### `GET /api/health`

Health check endpoint.

- **Response (`200 OK`)**: `{"status": "ok"}`

---

### `POST /api/register`

Submit a student membership registration (used by `registration_gdg_on_campus_ghrcem/register.html`).

- **Request Body (`application/json`)**:
  - `fullname` (string, trimmed, 2–100 chars)
  - `email` (valid email, trimmed & lowercased, max 254 chars, unique)
  - `phone` (string, trimmed, exactly 10 ASCII digits `^[0-9]{10}$`)
  - `department` (string, must match one of the HTML options):
    - `Computer Science & Engineering`
    - `Information Technology`
    - `CSE (AI & Machine Learning)`
    - `CSE (Data Science)`
    - `Electronics & Telecommunication`
    - `Mechanical Engineering`
    - `Civil Engineering`
    - `Other`
  - `year` (string, must match one of the HTML options):
    - `First Year`, `Second Year`, `Third Year`, `Final Year`
  - `interests` (non-empty list of strings, deduplicated, each matching):
    - `Web Development`, `AI & ML`, `Android Development`, `Cloud Computing`, `Open Source`, `Problem Solving`
  - `reason` (string, trimmed, 10–2000 chars)
- **Responses**:
  - `201 Created`: returns created record metadata (`id`, `fullname`, `email`, `department`, `year`, `interests`, `created_at`, `message`)
  - `409 Conflict`: duplicate email
  - `422 Unprocessable Entity`: validation error

---

### `POST /api/join-team`

Submit a core team application (used by `join-team_gdg_on_campus_ghrcem/join-team.html`).

- **Request Body (`application/json`)**:
  - `name` (string, trimmed, 2–100 chars)
  - `email` (valid email, trimmed & lowercased, max 254 chars, unique)
  - `year` (`First Year`, `Second Year`, `Third Year`, `Final Year`)
  - `domain` (string, must match one of the HTML options):
    - `Technical`, `Design`, `Content & Social Media`, `Event Management`, `Marketing & Outreach`, `Community Management`
  - `reason` (string, trimmed, 10–2000 chars)
- **Responses**:
  - `201 Created`: returns created record metadata (`id`, `name`, `email`, `year`, `domain`, `created_at`, `message`)
  - `409 Conflict`: duplicate email
  - `422 Unprocessable Entity`: validation error

---

### `GET /api/admin/registrations`

List all student registrations ordered newest first.

- **Headers**: `X-API-Key: <ADMIN_API_KEY>` (validated using constant-time `secrets.compare_digest`; denied if `ADMIN_API_KEY` is unset or mismatched)
- **Responses**:
  - `200 OK`: JSON array of registration records (`id`, `fullname`, `email`, `phone`, `department`, `year`, `interests`, `reason`, `created_at`)
  - `401 Unauthorized`: missing/invalid key or `ADMIN_API_KEY` not configured

---

### `GET /api/admin/team-applications`

List all core team applications ordered newest first.

- **Headers**: `X-API-Key: <ADMIN_API_KEY>`
- **Responses**:
  - `200 OK`: JSON array of team application records (`id`, `name`, `email`, `year`, `domain`, `reason`, `created_at`)
  - `401 Unauthorized`: missing/invalid key or `ADMIN_API_KEY` not configured

---

### Admin UI (`/admin.html`)

- Available directly at `/admin.html` (intentionally omitted from public navigation).
- Prompts for `ADMIN_API_KEY` in memory only (never stored in `localStorage`), fetches both admin endpoints, supports live search across both tables, renders all values with `textContent`, and exports CSV files with formula-injection protection (`=`, `+`, `-`, `@` prefixed with `'`).
