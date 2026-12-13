from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError

from src.database.connection import engine
from src.models.session import SessionModel
from src.services.session_service import SessionService


def test_session_is_persisted(db):
    created = SessionService.create_session(db)
    db.expire_all()
    fetched = db.scalar(
        select(SessionModel).where(SessionModel.session_id == created.session_id)
    )
    assert fetched is not None
    assert fetched.id is not None


def test_timestamps_round_trip_in_utc(db):
    created = SessionService.create_session(db)
    expected_created, expected_expires = created.created_at, created.expires_at
    db.expire_all()
    fetched = db.scalar(select(SessionModel))
    assert fetched.created_at == expected_created
    assert fetched.expires_at == expected_expires
    assert fetched.created_at.tzinfo is UTC
    assert fetched.expires_at - fetched.created_at == timedelta(minutes=30)


def test_duplicate_session_id_is_rejected(db):
    first = SessionService.create_session(db)
    now = datetime.now(UTC)
    db.add(
        SessionModel(
            session_id=first.session_id,
            created_at=now,
            expires_at=now + timedelta(minutes=30),
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_schema_has_expected_indexes():
    inspector = inspect(engine)
    indexed = [i["column_names"] for i in inspector.get_indexes("sessions")]
    assert ["expires_at"] in indexed
    unique = [u["column_names"] for u in inspector.get_unique_constraints("sessions")]
    unique += [
        i["column_names"] for i in inspector.get_indexes("sessions") if i["unique"]
    ]
    assert ["session_id"] in unique


def test_migration_is_at_head():
    with engine.connect() as conn:
        version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
    assert version == "002_documents_chunks"


def test_lookup_by_public_session_id(db):
    created = SessionService.create_session(db)
    db.expire_all()
    assert SessionService.get_valid_session(db, created.session_id).id == created.id


def test_lookup_unknown_session_id_returns_nothing(db):
    SessionService.create_session(db)
    found = db.scalar(select(SessionModel).where(SessionModel.session_id == "nope"))
    assert found is None
