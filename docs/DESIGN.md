# Requirements Analysis

## 1. Goal

A web app where a user uploads a PDF, **reviews and curates the chunks** (view, add, edit, delete), and then chats with the document using a low-cost LLM. Each user works inside a **temporary 30-minute session**; all data is discarded when the session expires. Target users: testers/reviewers who want to see how chunking quality affects RAG answers.

## 2. Features

### MVP
- Create a 30-minute session and check its status/remaining time
- Load a built-in sample document into a session (no upload needed)
- Upload a PDF and chunk it with configurable parameters (`page` or `recursive` mode, `max_chars`, `overlap_chars`)
- Chunk curation: list (filter by page, keyword search), add, edit, delete — vectors always stay in sync with Qdrant
- RAG chat scoped to the session, answers include citations (`chunk_id`, page number)
- Automatic cleanup of expired sessions (DB rows + Qdrant points)

### Later
- OCR fallback for scanned/image-only PDF pages (`pytesseract`, `ind+eng`)
- Support more file types (DOCX, TXT, Markdown)
- Split/merge chunk helpers in the UI
- Export curated chunks (JSON/CSV)
- Streaming chat responses

### Out of scope
- User accounts / login
- Persistent storage beyond a session
- Multiple collections per session

### Limits
- PDF only, text-based (no scanned/image pages in the MVP), max 5 MB, max 50 pages per upload
- Max 1 file per session (the sample counts as the session's file; uploading a second file returns `409 SESSION_FILE_LIMIT`)
- Chat `top_k` default 3, max 5

# System Design

## 3. Architecture

### Stack
- **Backend:** Python, FastAPI (**synchronous** endpoints — do not introduce async DB code), Pydantic (validation), Ruff (lint), pytest (unit, integration, e2e — already set up)
- **Frontend:** FastAPI + Jinja2 templates, minimal JS (fetch calls to the JSON API); layout with a sidebar: **Upload & Chunks** and **Chat**
- **Architecture pattern:** MVC (Model–View–Controller) with a service layer
- **Database:** MySql and Qdrant Cloud (single collection `chunks`)
- **PDF extraction:** `pdfplumber` (text-based PDFs only)
- **Session & chunk storage:** MySQL via SQLAlchemy (sync) + PyMySQL driver + Alembic migrations (already in the repo) — source of truth for chunk text/metadata
- **Embedding model:** FastEmbed, local, CPU, multilingual (Indonesian + English): `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, **384 dims**, ~118M params (the lightest multilingual option in FastEmbed; see section 8)
- **LLM:** lightweight model via Groq API
- **Cleanup:** background task (FastAPI lifespan loop) every 5 minutes
- **Deployment:** Docker (`Dockerfile` + `docker-compose.yml` for the app only); MySQL runs as a separate service in `docker-compose.yml` (data on a named volume) or as an external managed DB

### Data flow
```mermaid
flowchart LR
  U[Client] -->|PDF + params| I[Ingest service]
  I --> X[Extract text per page]
  X --> C[Chunker: page / recursive]
  C --> DB[(MySQL: chunks)]
  C --> E[Embedding]
  E --> Q[(Qdrant)]
  U -->|edit / add / delete chunk| CH[Chunk service]
  CH --> DB
  CH -->|re-embed + upsert / delete| Q
  U -->|question| R[RAG service]
  R -->|"filter session_id, expires_at > now"| Q
  R --> L[Low-cost LLM]
  L -->|answer + citations| U
```

### Key rules
- **MySQL is the source of truth**; Qdrant mirrors it. Every chunk write updates both (DB first, then Qdrant). If the Qdrant call fails, roll back the DB change and return an error.
- Every Qdrant query **must** filter by `session_id` and `expires_at > now` — never search across sessions.
- Any request to an expired or unknown session returns `404` (unknown) or `410 Gone` (expired).
- The Qdrant point ID equals `chunk_id` (UUID), so upsert/delete is direct.

## 4. Data Model

Database: **MySQL**. Follow the pattern already used in `src/models/session.py`:
- Internal primary key `id`: `BIGINT UNSIGNED`, auto-increment (used for foreign keys and joins).
- Public identifier (`session_id`, `document_id`, `chunk_id`): UUID string `CHAR(36)`, unique — this is what the API exposes. Never expose the internal `id`.
- All datetimes use the custom `UTCDateTime` type (stored and returned in UTC).
- Every model change requires an Alembic migration.

### `sessions` (exists — `src/models/session.py`)
| Field | Type | Notes |
|---|---|---|
| id | BIGINT UNSIGNED (PK, auto-increment) | internal |
| session_id | CHAR(36), unique | public UUID |
| created_at | UTCDateTime | |
| expires_at | UTCDateTime, indexed | `created_at + 30 min`; index used by the cleanup job |

### `documents` (new)
| Field | Type | Notes |
|---|---|---|
| id | BIGINT UNSIGNED (PK, auto-increment) | internal |
| document_id | CHAR(36), unique | public UUID |
| session_id | BIGINT UNSIGNED (FK → sessions.id, ON DELETE CASCADE), **unique** (max 1 file per session) | |
| filename | VARCHAR(255) | |
| page_count | INT | |
| is_sample | BOOLEAN | true for the built-in sample |
| chunk_mode | ENUM(`page`, `recursive`) | |
| max_chars | INT | |
| overlap_chars | INT | |
| created_at | UTCDateTime | |

### `chunks` (new)
| Field | Type | Notes |
|---|---|---|
| id | BIGINT UNSIGNED (PK, auto-increment) | internal |
| chunk_id | CHAR(36), unique | public UUID; also the Qdrant point ID |
| session_id | BIGINT UNSIGNED (FK → sessions.id, ON DELETE CASCADE), indexed | |
| document_id | BIGINT UNSIGNED (FK → documents.id, ON DELETE CASCADE), nullable | null for manual chunks without a source document |
| page | INT, nullable, indexed | source page number |
| order_index | INT | position within the document |
| text | TEXT (MEDIUMTEXT if chunks can be large) | |
| metadata | JSON | notes, tags |
| status | ENUM(`original`, `edited`, `manual`) | |
| created_at / updated_at | UTCDateTime | |

`ON DELETE CASCADE` means deleting an expired session removes its documents and chunks in MySQL; the cleanup job must also delete the matching Qdrant points (filter by `session_id`).
Keyword search (`?q=`) uses `LIKE '%term%'` on `chunks.text` for the MVP.

### Qdrant point payload
```json
{
  "session_id": "uuid",
  "document_id": "uuid | null",
  "chunk_id": "uuid",
  "page": 3,
  "text": "...",
  "expires_at": 1765500000
}
```
`expires_at` is stored as a Unix timestamp so it can be used in a range filter. Create payload indexes on `session_id` and `expires_at`.

## 5. API

Base path: `/api/v1` (already used by the existing router). All endpoints are documented in Swagger (`/docs`). All IDs are UUIDs.
Note: every path uses the plural `/sessions`, for consistency. The existing `POST /api/v1/session` must be renamed to `POST /api/v1/sessions` (update its tests).

### Sessions
| Method | Path | Description |
|---|---|---|
| POST | `/sessions` | Create a session. Returns `session_id`, `created_at`, `expires_at`, `expires_in_seconds`. **(implemented)** |
| GET | `/sessions/{session_id}` | Status, `expires_in_seconds`, stats (`document_count`, `chunk_count`). |
| POST | `/sessions/{session_id}/sample` | Load the built-in sample PDF (default chunking params). |

### Ingest
| Method | Path | Description |
|---|---|---|
| POST | `/sessions/{session_id}/ingest` | `multipart/form-data`: `file` (PDF, max 5 MB, max 50 pages), `mode` (`page`\|`recursive`), `max_chars` (default 500), `overlap_chars` (default 100, must be < `max_chars`). Fails with `409 SESSION_FILE_LIMIT` if the session already has a file. Extracts, chunks, saves, embeds, upserts. Returns `document_id`, `chunk_count`, `skipped_pages`. |

### Chunks
| Method | Path | Description |
|---|---|---|
| GET | `/sessions/{session_id}/chunks` | List chunks. Query: `page`, `q` (keyword, case-insensitive), `document_id`, `limit`, `offset`. |
| POST | `/sessions/{session_id}/chunks` | Add a manual chunk: `text`, optional `page`, `document_id`, `metadata`. Status `manual`. Embeds + upserts. |
| PUT | `/sessions/{session_id}/chunks/{chunk_id}` | Update `text` and/or `metadata`. Status → `edited`. Re-embeds + upserts. |
| DELETE | `/sessions/{session_id}/chunks/{chunk_id}` | Delete from MySQL and Qdrant. Returns `204`. |

### Chat
| Method | Path | Description |
|---|---|---|
| POST | `/sessions/{session_id}/chat` | Body: `question`, optional `top_k` (default 3, max 5). Vector search with filter `session_id` + `expires_at > now`, builds a compact prompt, calls the LLM. Returns `answer` and `citations: [{chunk_id, page, score}]`. If no relevant chunk is found, the answer says so instead of guessing. |

### Error format
```json
{ "error": { "code": "SESSION_EXPIRED", "message": "Session has expired." } }
```
Common codes: `SESSION_NOT_FOUND` (404), `SESSION_EXPIRED` (410), `CHUNK_NOT_FOUND` (404), `INVALID_FILE` (400), `FILE_TOO_LARGE` (413), `SESSION_FILE_LIMIT` (409), `VALIDATION_ERROR` (422), `UPSTREAM_ERROR` (502, embedding/LLM/Qdrant failure).

## 6. Decisions

### Decided
- **Embedding:** FastEmbed (CPU, no GPU, no PyTorch) with `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, 384 dims, ~118M parameters. Chosen as the lightest multilingual option that supports Indonesian. It runs in the container, so it must stay small. Its input limit is about 128 tokens, which is why the default chunk size is 500 characters.
  - Fallback: `intfloat/multilingual-e5-small` (also 384 dims, similar size, 512-token input, usually better retrieval). Switch only if manual tests show poor retrieval. It needs `query: ` / `passage: ` prefixes. Keep the name in `EMBEDDING_MODEL`.
  - Not chosen: `all-MiniLM-L6-v2` is lighter but English-only, so it fails for Indonesian documents.
- **LLM (chat):** lightweight model via the Groq API (model name in `LLM_MODEL`). No chat model runs inside the container, so its size does not affect local resources.
- **Frontend:** full-stack FastAPI — server-rendered pages (Jinja2) with a sidebar linking to the Upload/Chunks page and the Chat page.