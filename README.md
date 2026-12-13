# RAG

A lightweight Retrieval-Augmented Generation (RAG) 

## Requirements

- Python 3.11+
- MySQL 8.0+ (MariaDB 10.4 was used for verification)
- Dependencies are declared in `pyproject.toml`

## Quick start

### 1. Create and activate a virtual environment

```bash
python -m venv venv
```

- **Windows (PowerShell)**: `.\venv\Scripts\Activate.ps1`
- **Windows (Git Bash)**: `source venv/Scripts/activate`
- **macOS / Linux**: `source venv/bin/activate`

### 2. Install dependencies

```bash
pip install -e . pytest httpx ruff
```

### 3. Configure the environment

```bash
cp .env.example .env        # PowerShell: Copy-Item .env.example .env
```

Edit `.env` and set the database values:

| Variable | Default | Description |
| --- | --- | --- |
| `APP_NAME` | `Session API` | Application name |
| `APP_ENV` | `development` | Environment name |
| `APP_LOG_LEVEL` | `INFO` | Log level |
| `DB_HOST` | `127.0.0.1` | MySQL host |
| `DB_PORT` | `3306` | MySQL port |
| `DB_NAME` | `session_api` | Database name |
| `DB_USER` | `root` | Database user |
| `DB_PASSWORD` | `change_me` | Database password |

### 4. Create the databases

Make sure MySQL is running, then:

```sql
CREATE DATABASE session_api CHARACTER SET utf8mb4;
CREATE DATABASE session_api_test CHARACTER SET utf8mb4;  -- only needed for tests
```

### 5. Run migrations and start the server

```bash
alembic upgrade head
uvicorn main:app --reload
```

The server listens on <http://127.0.0.1:8000>. Docs: Swagger UI `/docs`, ReDoc `/redoc`, OpenAPI JSON `/openapi.json`.

### 6. Try it

```bash
curl -X POST http://127.0.0.1:8000/api/v1/sessions
```

`POST /api/v1/sessions` creates a session that expires 30 minutes after creation and returns `session_id`, `created_at`, `expires_at` (UTC) and `expires_in_seconds` (remaining lifetime).

## Tests and lint

Tests use the database named by `TEST_DB_NAME` (default `session_api_test`), reset it via Alembic, and never touch `DB_NAME`. A running MySQL is required for the API tests.

```bash
pytest -v                    # everything
pytest tests/unit -v
pytest tests/integration -v
pytest tests/e2e -v
ruff check .
ruff format --check .
```

## Notes

- Timestamps are stored as naive UTC `DATETIME(6)` and returned timezone-aware.
- Schema changes go through Alembic (`migrations/versions/`); the ORM does not create tables.

## Troubleshooting

- **Cannot connect to the database**: check that MySQL is running and that `DB_*` in `.env` are correct.
- **Tests fail on connect**: create `session_api_test` first.
- **PowerShell blocks activation**: run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
