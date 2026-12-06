# RAG

A lightweight Retrieval-Augmented Generation (RAG) project setup for processing and ingesting documents.

## Purpose

This project provides utilities to extract text from PDF documents, normalize whitespace, and prepare clean text suitable for embedding and downstream RAG tasks.

## Requirements

- **Python**: Python 3.8 or higher (Python 3.12+ recommended).
- **Dependencies**: Listed in `requirements.txt` (primarily `pdfplumber` for PDF parsing).

## Setup Instructions

### 1. Create a Virtual Environment

Open a terminal in the project root and run:

```bash
python -m venv venv
```

### 2. Activate the Virtual Environment

- **Windows (PowerShell)**:
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **macOS / Linux / Git Bash**:
  ```bash
  source venv/Scripts/activate
  ```

### 3. Install Dependencies

Install the required packages using `pip`:

```bash
pip install -r requirements.txt
```

## Usage

To extract and normalize text from a PDF file, run the `main.py` script:

```bash
python main.py path/to/document.pdf
```

### Options

- `-o`, `--output`: Specify a custom path for the output text file. If omitted, the script automatically writes the normalized text to a `.txt` file with the same base name as the input PDF (e.g., `document.txt`).

## Running Tests

To run the test suite using `pytest`:

```bash
python -m pytest
```

## Session API

`POST /api/v1/session` creates a session that expires 30 minutes after creation and returns
`session_id`, `created_at`, `expires_at` (UTC) and `expires_in_seconds` (remaining lifetime).

Stack: FastAPI, SQLAlchemy 2.0, PyMySQL, Alembic, Pydantic v2, pytest, Ruff. Requires Python 3.11+ and MySQL 8.0+ (MariaDB 10.4 was used for verification).

### Setup

```bash
python -m venv venv && source venv/Scripts/activate   # Windows Git Bash; PowerShell: .env\Scripts\Activate.ps1
pip install -e . pytest httpx ruff
cp .env.example .env   # then edit DB_* values
```

Create the databases (`session_api` and, for tests, `session_api_test`):

```sql
CREATE DATABASE session_api CHARACTER SET utf8mb4;
CREATE DATABASE session_api_test CHARACTER SET utf8mb4;
```

### Migrate and run

```bash
alembic upgrade head
uvicorn main:app --reload
```

Docs: Swagger UI `/docs`, ReDoc `/redoc`, OpenAPI JSON `/openapi.json`.

### Tests and lint

Tests use the database named by `TEST_DB_NAME` (default `session_api_test`), reset it via Alembic, and never touch `DB_NAME`. A running MySQL is required.

```bash
pytest tests/unit -v
pytest tests/integration -v
pytest tests/e2e -v
pytest -v
ruff check .
ruff format --check .
```

### Layout

`main.py` (app) -> `src/routers` -> `src/controllers` -> `src/services` -> `src/models` / `src/database`; plus `src/schemas`, `src/config`, `src/core`, `migrations/`, `tests/{unit,integration,e2e}`.

### Notes

- Timestamps are stored as naive UTC `DATETIME(6)` and returned timezone-aware.
- The PDF ingestion CLI formerly in `main.py` now lives in `src/services` (`ingest.py` is a compatibility alias for tests).
- Expired-session cleanup, retrieval and auth are out of scope.
