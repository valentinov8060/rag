import uuid
from datetime import UTC, timedelta
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import OperationalError

from src.core.exceptions import SessionCreationError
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
