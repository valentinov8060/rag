import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.core.exceptions import (
    SessionCreationError,
    SessionExpiredError,
    SessionNotFoundError,
)
from src.core.logging import logger
from src.models.chunk import ChunkModel
from src.models.document import DocumentModel
from src.models.session import SessionModel

SESSION_LIFETIME = timedelta(minutes=30)


class SessionService:
    @staticmethod
    def create_session(db: Session) -> SessionModel:
        """Create and persist a session that expires 30 minutes from now (UTC)."""
        created_at = datetime.now(UTC)
        expires_at = created_at + SESSION_LIFETIME

        record = SessionModel(
            session_id=str(uuid.uuid4()),
            created_at=created_at,
            expires_at=expires_at,
        )
        try:
            db.add(record)
            db.commit()
            db.refresh(record)
        except SQLAlchemyError as exc:
            db.rollback()
            logger.exception("Failed to persist session")
            raise SessionCreationError("Could not create session") from exc

        logger.info("Created session %s", record.session_id)
        return record

    @staticmethod
    def get_valid_session(db: Session, session_id: str) -> SessionModel:
        """Return the session by public UUID, or raise if unknown or expired."""
        record = db.scalar(
            select(SessionModel).where(SessionModel.session_id == session_id)
        )
        if record is None:
            raise SessionNotFoundError()
        if record.expires_at <= datetime.now(UTC):
            raise SessionExpiredError()
        return record

    @staticmethod
    def count_documents(db: Session, session: SessionModel) -> int:
        """Number of documents attached to the session."""
        return db.scalar(
            select(func.count())
            .select_from(DocumentModel)
            .where(DocumentModel.session_id == session.id)
        )

    @staticmethod
    def count_chunks(db: Session, session: SessionModel) -> int:
        """Number of chunks belonging to the session."""
        return db.scalar(
            select(func.count())
            .select_from(ChunkModel)
            .where(ChunkModel.session_id == session.id)
        )
