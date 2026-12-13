# AGENTS.md

Guidelines for AI agents working on this repository. Read this first, every task.

## Project context
- RAG app with self-curated chunking: FastAPI (full-stack) + MySQL + Qdrant Cloud + Groq LLM.
- Goals, features, architecture, data model, API, and implementation status are in `docs/DESIGN.md`.
  Read it when a task adds a feature, touches the data model/API, or changes architecture.
- Your job: implement the GitHub issue you are given. Stay within its scope; don't fix unrelated things (mention them in your summary instead).

## API documentation (Swagger)
- Swagger UI is served at `/docs` and the OpenAPI schema at `/openapi.json` (FastAPI defaults). Don't disable them.
- Every endpoint must be documented, with:
  - `summary` (short) and `description` (what it does, side effects, expiry rules),
  - `response_model` for the success response,
  - `status_code` for the success status,
  - `responses` for each error the endpoint can return (e.g. `404`, `410`, `409`, `413`, `422`, `502`), using the error format in `docs/DESIGN.md` section 5.
- Describe every request field and query/path parameter in its Pydantic schema with `Field(description=..., examples=[...])`. Swagger shows these, so they replace the need for extra docs.
- Use `tags` per feature (e.g. `Sessions`, `Ingest`, `Chunks`, `Chat`) so the Swagger UI stays grouped.
- Never leave Swagger out of date: if you change an endpoint's path, parameters, or responses, update its metadata and schemas in the same change.
- Add an e2e test that the endpoint appears in `/openapi.json` with the expected path and method.
- Don't document internal `id` values; only the public UUIDs.

## README.md
- `README.md` is the guide for running the project. Create it if it is missing; update it when your change affects how someone sets up or runs the app.
- Keep it short and runnable — commands a reader can copy without guessing. It should cover:
  - what the project is (2–3 sentences),
  - prerequisites (Python version, MySQL, a Qdrant Cloud cluster, a Groq API key),
  - setup: create a virtualenv, `pip install -r requirements.txt`, copy `.env.example` to `.env` and fill it in, `alembic upgrade head`,
  - how to run: `uvicorn main:app --reload`, plus the URLs for the app and Swagger (`/docs`),
  - how to run the tests and the Ruff checks,
  - how to run with Docker, once that exists.
- Update it when you add or rename an env variable, change a command, add a setup step (a new service, a migration, a model download), or change how the app is started.
- Don't duplicate `docs/DESIGN.md` in it: README is about running the project, DESIGN is about how it is built. Link to DESIGN instead of copying it.
- Don't put real keys, passwords, or connection strings in it — use placeholders.

## Code style
- Follow Ruff (lint + format). Fix all issues before finishing.
- Add comments that explain *why*, plus docstrings for public functions and classes.
- Use the `logging` module (logger per module); never `print()`. Never log secrets or full document text.
- Config comes from environment variables via `src/config`. Never hardcode keys or URLs.

## Database
- Every model change needs a new Alembic migration (`alembic revision --autogenerate -m "..."`), reviewed by hand.
- Never edit or delete existing migrations.
- Tests must use the separate test database, never the development database.

## Testing
- Mock external services (Groq, Qdrant, embedding model) in unit tests.
- All tests and both Ruff checks must pass before you finish.

## Don'ts
- Don't commit, push, or create branches — the user handles all git operations.
- Don't commit or modify `.env`; add new variables to `.env.example` instead.
- Don't add new dependencies unless the issue needs them; if you do, add them to `requirements.txt` and say why.