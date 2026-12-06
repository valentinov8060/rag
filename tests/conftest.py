import os

# Force a dedicated test database before the application is imported.
os.environ["DB_NAME"] = os.environ.get("TEST_DB_NAME", "session_api_test")

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import text  # noqa: E402

from src.database.connection import SessionLocal, engine  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    """Apply Alembic migrations to a fresh test database."""
    config = Config("alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield
    engine.dispose()


@pytest.fixture
def db(migrated_database):
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM sessions"))
