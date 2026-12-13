import uuid
from datetime import UTC, datetime, timedelta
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
    response = client.post("/api/v1/sessions")
    assert response.status_code == 201
    data = response.json()
    assert set(data) == {"session_id", "created_at", "expires_at", "expires_in_seconds"}
    uuid.UUID(data["session_id"])
    created = datetime.fromisoformat(data["created_at"])
    expires = datetime.fromisoformat(data["expires_at"])
    assert expires - created == timedelta(minutes=30)
    assert 0 <= data["expires_in_seconds"] <= 1800


def test_session_is_stored_in_database(client, db):
    session_id = client.post("/api/v1/sessions").json()["session_id"]
    db.expire_all()
    assert db.scalar(select(SessionModel).where(SessionModel.session_id == session_id))


def test_two_calls_create_distinct_sessions(client):
    first = client.post("/api/v1/sessions").json()["session_id"]
    second = client.post("/api/v1/sessions").json()["session_id"]
    assert first != second


def test_database_failure_returns_safe_500():
    broken = MagicMock()
    broken.commit.side_effect = OperationalError(
        "INSERT secret_table", {}, Exception("password=hunter2")
    )
    app = create_app()
    app.dependency_overrides[get_db] = lambda: broken
    with TestClient(app, raise_server_exceptions=False) as c:
        response = c.post("/api/v1/sessions")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert "hunter2" not in response.text
    broken.rollback.assert_called_once()


def test_old_singular_path_is_gone(client):
    assert client.post("/api/v1/session").status_code == 404


def test_get_session_status(client):
    sid = client.post("/api/v1/sessions").json()["session_id"]
    response = client.get(f"/api/v1/sessions/{sid}")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == sid
    assert 1790 <= data["expires_in_seconds"] <= 1800
    assert data["document_count"] == 0
    assert data["chunk_count"] == 0


def test_get_unknown_session_returns_404(client):
    response = client.get(f"/api/v1/sessions/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "SESSION_NOT_FOUND", "message": "Session not found."}
    }


def test_get_expired_session_returns_410(client, db):
    sid = client.post("/api/v1/sessions").json()["session_id"]
    record = db.scalar(select(SessionModel).where(SessionModel.session_id == sid))
    record.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    response = client.get(f"/api/v1/sessions/{sid}")
    assert response.status_code == 410
    assert response.json()["error"]["code"] == "SESSION_EXPIRED"


def test_get_invalid_uuid_returns_422(client):
    response = client.get("/api/v1/sessions/not-a-uuid")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_openapi_documents_sessions_endpoints(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "post" in paths["/api/v1/sessions"]
    assert "get" in paths["/api/v1/sessions/{session_id}"]
    assert "/api/v1/session" not in paths


def test_status_counts_reflect_database(client, db):
    from tests.integration.test_document_chunk_models import (
        make_chunk,
        make_document,
    )

    sid = client.post("/api/v1/sessions").json()["session_id"]
    record = db.scalar(select(SessionModel).where(SessionModel.session_id == sid))
    doc = make_document(record)
    db.add(doc)
    db.commit()
    db.add_all([make_chunk(record, doc, i) for i in range(3)])
    db.commit()
    data = client.get(f"/api/v1/sessions/{sid}").json()
    assert data["document_count"] == 1
    assert data["chunk_count"] == 3
