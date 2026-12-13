import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import OperationalError

from src.controllers.session_controller import SessionController
from src.core.exceptions import (
    SessionCreationError,
    SessionExpiredError,
    SessionNotFoundError,
)
from src.models.session import SessionModel
from src.schemas.session import SessionStatusSchema
from src.services.session_service import SessionService


def test_new_session_has_valid_uuid():
    record = SessionService.create_session(MagicMock())
    assert str(uuid.UUID(record.session_id)) == record.session_id


def test_created_at_is_utc():
    record = SessionService.create_session(MagicMock())
    assert record.created_at.tzinfo is UTC


def test_expires_at_is_exactly_30_minutes_later():
    record = SessionService.create_session(MagicMock())
    assert record.expires_at - record.created_at == timedelta(minutes=30)


def test_service_adds_and_commits():
    db = MagicMock()
    record = SessionService.create_session(db)
    db.add.assert_called_once_with(record)
    db.commit.assert_called_once()


def test_failed_commit_rolls_back_and_raises():
    db = MagicMock()
    db.commit.side_effect = OperationalError("stmt", {}, Exception("boom"))
    with pytest.raises(SessionCreationError):
        SessionService.create_session(db)
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()


def _db_returning(record):
    db = MagicMock()
    db.scalar.return_value = record
    return db


@pytest.fixture(autouse=True)
def _zero_counts(monkeypatch):
    # Counts need a real database; unit tests only exercise expiry maths.
    monkeypatch.setattr(SessionService, "count_documents", lambda db, s: 0)
    monkeypatch.setattr(SessionService, "count_chunks", lambda db, s: 0)


def _record(expires_in: timedelta):
    now = datetime.now(UTC)
    return SessionModel(
        session_id=str(uuid.uuid4()), created_at=now, expires_at=now + expires_in
    )


def test_get_valid_session_returns_record():
    record = _record(timedelta(minutes=5))
    assert SessionService.get_valid_session(_db_returning(record), "x") is record


def test_get_unknown_session_raises_not_found():
    with pytest.raises(SessionNotFoundError):
        SessionService.get_valid_session(_db_returning(None), "x")


def test_get_expired_session_raises_expired():
    with pytest.raises(SessionExpiredError):
        SessionService.get_valid_session(
            _db_returning(_record(timedelta(seconds=-1))), "x"
        )


def test_expires_in_seconds_is_never_negative_at_boundary():
    record = _record(timedelta(seconds=0.2))
    result = SessionController.get_session_status(_db_returning(record), "x")
    assert result.expires_in_seconds == 0


def test_expires_in_seconds_is_computed():
    record = _record(timedelta(seconds=100, milliseconds=500))
    result = SessionController.get_session_status(_db_returning(record), "x")
    assert 99 <= result.expires_in_seconds <= 100


def test_status_schema_serialises_utc():
    now = datetime.now(UTC)
    schema = SessionStatusSchema(
        session_id="a",
        created_at=now,
        expires_at=now,
        expires_in_seconds=0,
        document_count=0,
        chunk_count=0,
    )
    data = schema.model_dump(mode="json")
    assert data["created_at"].endswith("Z") or data["created_at"].endswith("+00:00")
    assert data["expires_at"].endswith("Z") or data["expires_at"].endswith("+00:00")
