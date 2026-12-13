import uuid
from datetime import UTC, datetime
from time import sleep

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.models.chunk import ChunkModel, ChunkStatus
from src.models.document import ChunkMode, DocumentModel
from src.models.session import SessionModel
from src.services.session_service import SessionService


def make_document(session, **kw):
    return DocumentModel(
        document_id=str(uuid.uuid4()),
        session_id=session.id,
        filename="a.pdf",
        page_count=2,
        chunk_mode=ChunkMode.PAGE,
        max_chars=500,
        overlap_chars=100,
        created_at=datetime.now(UTC),
        **kw,
    )


def make_chunk(session, document=None, index=0, **kw):
    now = datetime.now(UTC)
    return ChunkModel(
        chunk_id=str(uuid.uuid4()),
        session_id=session.id,
        document_id=document.id if document else None,
        order_index=index,
        text=f"chunk {index}",
        status=ChunkStatus.ORIGINAL,
        created_at=now,
        updated_at=now,
        **kw,
    )


@pytest.fixture
def populated(db):
    session = SessionService.create_session(db)
    doc = make_document(session)
    db.add(doc)
    db.commit()
    db.add_all([make_chunk(session, doc, i, page=i + 1) for i in range(3)])
    db.commit()
    return session, doc


def test_round_trip(db, populated):
    session, doc = populated
    db.expire_all()
    fetched = db.scalar(select(DocumentModel))
    assert fetched.filename == "a.pdf"
    assert fetched.is_sample is False
    assert fetched.chunk_mode is ChunkMode.PAGE
    chunks = db.scalars(select(ChunkModel).order_by(ChunkModel.order_index)).all()
    assert [c.text for c in chunks] == ["chunk 0", "chunk 1", "chunk 2"]
    assert [c.page for c in chunks] == [1, 2, 3]


def test_second_document_for_session_rejected(db, populated):
    session, _ = populated
    db.add(make_document(session))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_duplicate_document_id_rejected(db, populated):
    _, doc = populated
    other = SessionService.create_session(db)
    dup = make_document(other)
    dup.document_id = doc.document_id
    db.add(dup)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_duplicate_chunk_id_rejected(db, populated):
    session, doc = populated
    existing = db.scalar(select(ChunkModel))
    dup = make_chunk(session, doc, 9)
    dup.chunk_id = existing.chunk_id
    db.add(dup)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_manual_chunk_without_document(db):
    session = SessionService.create_session(db)
    chunk = make_chunk(session)
    chunk.status = ChunkStatus.MANUAL
    db.add(chunk)
    db.commit()
    assert chunk.document_id is None


def test_session_delete_cascades(db, populated):
    session, _ = populated
    db.delete(session)
    db.commit()
    db.expire_all()
    assert db.scalar(select(DocumentModel)) is None
    assert db.scalar(select(ChunkModel)) is None


def test_document_delete_cascades_to_chunks_only(db, populated):
    session, doc = populated
    db.delete(doc)
    db.commit()
    db.expire_all()
    assert db.scalar(select(ChunkModel)) is None
    assert db.scalar(select(SessionModel)) is not None


def test_metadata_round_trip(db):
    session = SessionService.create_session(db)
    db.add(make_chunk(session, chunk_metadata={"tags": ["a"], "note": "x"}))
    db.commit()
    db.expire_all()
    assert db.scalar(select(ChunkModel)).chunk_metadata == {"tags": ["a"], "note": "x"}


def test_timestamps_utc_and_updated_at_changes(db):
    session = SessionService.create_session(db)
    chunk = make_chunk(session)
    db.add(chunk)
    db.commit()
    db.expire_all()
    chunk = db.scalar(select(ChunkModel))
    assert chunk.created_at.tzinfo is UTC
    assert chunk.updated_at.tzinfo is UTC
    before = chunk.updated_at
    sleep(0.01)
    chunk.text = "changed"
    db.commit()
    db.expire_all()
    assert db.scalar(select(ChunkModel)).updated_at > before


def test_count_helpers(db, populated):
    session, _ = populated
    empty = SessionService.create_session(db)
    assert SessionService.count_documents(db, session) == 1
    assert SessionService.count_chunks(db, session) == 3
    assert SessionService.count_documents(db, empty) == 0
    assert SessionService.count_chunks(db, empty) == 0


def test_migration_downgrade_and_upgrade_again():
    config = Config("alembic.ini")
    command.downgrade(config, "-1")
    command.upgrade(config, "head")
