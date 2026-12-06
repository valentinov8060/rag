import uuid
from datetime import datetime, timedelta
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from main import create_app
from src.database.connection import get_db
from src.models.session import SessionModel


@pytest.fixture
def client(db):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def test_create_session_returns_expected_payload(client):
    response = client.post("/api/v1/session")
    assert response.status_code == 201
    data = response.json()
    assert set(data) == {"session_id", "created_at", "expires_at", "expires_in_seconds"}
    uuid.UUID(data["session_id"])
    created = datetime.fromisoformat(data["created_at"])
    expires = datetime.fromisoformat(data["expires_at"])
    assert expires - created == timedelta(minutes=30)
    assert 0 <= data["expires_in_seconds"] <= 1800


def test_session_is_stored_in_database(client, db):
    session_id = client.post("/api/v1/session").json()["session_id"]
    db.expire_all()
    assert db.scalar(select(SessionModel).where(SessionModel.session_id == session_id))


def test_two_calls_create_distinct_sessions(client):
    first = client.post("/api/v1/session").json()["session_id"]
    second = client.post("/api/v1/session").json()["session_id"]
    assert first != second


def test_database_failure_returns_safe_500():
    broken = MagicMock()
    broken.commit.side_effect = OperationalError(
        "INSERT secret_table", {}, Exception("password=hunter2")
    )
    app = create_app()
    app.dependency_overrides[get_db] = lambda: broken
    with TestClient(app, raise_server_exceptions=False) as c:
        response = c.post("/api/v1/session")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert "hunter2" not in response.text
    broken.rollback.assert_called_once()
