# URL Shortener (Monolithic MVP)

A lightweight, modular URL shortener built from scratch with **Python**, **Flask**, **SQLAlchemy 2.0**, and **PostgreSQL**. Designed around clean Low-Level Design (LLD) principles—strict separation of concerns, cryptographic Base62 short-code generation, atomic collision handling, and interactive OpenAPI/Swagger documentation.

---

## Architecture & Design Highlights

* **Modular Monolith Structure:** Separates HTTP routing (`routes/`), domain business logic (`services/`), ORM persistence (`models/`), and environment configuration (`config.py`) using Flask's **Application Factory pattern**.
* **Cryptographic Base62 Short Codes:** Uses Python's `secrets` module over `[0-9a-zA-Z]` ($62^6 \approx 56.8\text{ billion}$ combinations) to generate URL-safe, unguessable 6-character identifiers without requiring URL percent-encoding.
* **Atomic Collision Handling:** Relies on PostgreSQL's `PRIMARY KEY` constraint with optimistic insert retries (`IntegrityError` rollback loop) rather than a separate pre-check `SELECT` query, avoiding an extra database round-trip and eliminating race conditions.
* **HTTP `302 Found` Redirects & Lazy Expiration:** Uses temporary redirects (`302`) instead of permanent (`301`) so browsers do not permanently cache destinations—enabling server-side TTL expiration checks and future click analytics.
* **Interactive Documentation & Web UI:** Includes both a browser-accessible HTML/JS frontend (`/`) and auto-generated Swagger UI (`/apidocs/`).

---

## Project Structure

```text
url-shortener/
├── app/
│   ├── __init__.py          # Application factory (create_app), DB init, blueprint registration
│   ├── config.py            # Centralized environment & connection pool configuration
│   ├── extensions.py        # Unbound SQLAlchemy & Flasgger instances (prevents circular imports)
│   ├── models/
│   │   └── url.py           # SQLAlchemy 2.0 `Url` model mapped to PostgreSQL `urls` table
│   ├── services/
│   │   └── shortener.py     # URL validation, Base62 generation, collision retry, lazy expiration
│   ├── routes/
│   │   ├── health.py        # GET /health (API + PostgreSQL connectivity check)
│   │   └── urls.py          # GET /, POST /api/shorten, GET /<short_code>
│   └── templates/
│       └── index.html       # Single-page web UI for shortening and copying links
├── .env.example             # Environment variable template
├── .gitignore
├── requirements.txt
└── run.py                   # WSGI development server entrypoint
```

---

## Tech Stack

* **Backend:** Python 3.12, Flask 3.1, Flasgger (Swagger UI)
* **Database & ORM:** PostgreSQL 16 (Docker), SQLAlchemy 2.1, `psycopg` (v3)
* **Frontend:** Jinja2, HTML5, CSS3, Vanilla JavaScript (`fetch` API)

---

## Getting Started

### 1. Prerequisites
* Python 3.11+ (or Conda/uv)
* Docker

### 2. Start the PostgreSQL Container
```bash
docker run -d \
  --name pgdb \
  -e POSTGRES_USER=server \
  -e POSTGRES_PASSWORD=pass \
  -e POSTGRES_DB=urlsdb \
  -p 5432:5432 \
  postgres:16
```

### 3. Configure Environment Variables
Copy the example environment file and adjust values if needed:
```bash
cp .env.example .env
```

Default `.env` configuration:
```env
POSTGRES_USER=server
POSTGRES_PASSWORD=pass
POSTGRES_DB=urlsdb
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432

DATABASE_URL=postgresql+psycopg://server:pass@127.0.0.1:5432/urlsdb
BASE_URL=http://127.0.0.1:5000
DEFAULT_EXPIRY_DAYS=30
```

### 4. Install Dependencies & Run the Server
```bash
pip install -r requirements.txt
flask --app run run --debug
```
On startup, SQLAlchemy automatically creates the `urls` table in `urlsdb`.

---

## Usage & Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Web UI to shorten URLs and copy generated links |
| `GET` | `/apidocs/` | Interactive Swagger UI documentation |
| `GET` | `/health` | Service and PostgreSQL health check |
| `POST` | `/api/shorten` | Create a new short URL (`201 Created`) |
| `GET` | `/<short_code>` | Redirect to the original long URL (`302 Found`) |

### Example `curl` Requests

**Create a short URL:**
```bash
curl -X POST http://127.0.0.1:5000/api/shorten \
  -H "Content-Type: application/json" \
  -d '{
    "long_url": "https://www.postgresql.org/docs/16/index.html",
    "expires_in_hours": 24
  }'
```

**Response (`201 Created`):**
```json
{
  "short_code": "a8X9kP",
  "short_url": "http://127.0.0.1:5000/a8X9kP",
  "long_url": "https://www.postgresql.org/docs/16/index.html",
  "created_at": "2026-12-14T04:00:00+00:00",
  "expires_at": "2026-12-15T04:00:00+00:00"
}
```

**Follow the redirect:**
```bash
curl -i http://127.0.0.1:5000/a8X9kP
```

---

## Roadmap

* [ ] Add Redis cache-aside layer for low-latency `GET /<short_code>` lookups
* [ ] Add IP/token-bucket rate limiting on `POST /api/shorten`
* [ ] Implement user authentication (`user_id` foreign key already provisioned in `urls` schema)
* [ ] Add automated unit and integration test suite with `pytest`