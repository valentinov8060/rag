from datetime import UTC, datetime

from sqlalchemy.orm import Session

from src.schemas.session import SessionResponseSchema, SessionStatusSchema
from src.services.session_service import SessionService


class SessionController:
    @staticmethod
    def create_new_session(db: Session) -> SessionResponseSchema:
        record = SessionService.create_session(db)
        remaining = (record.expires_at - datetime.now(UTC)).total_seconds()
        return SessionResponseSchema(
            session_id=record.session_id,
            created_at=record.created_at,
            expires_at=record.expires_at,
            expires_in_seconds=max(0, int(remaining)),
        )

    @staticmethod
    def get_session_status(db: Session, session_id: str) -> SessionStatusSchema:
        record = SessionService.get_valid_session(db, session_id)
        remaining = (record.expires_at - datetime.now(UTC)).total_seconds()
        return SessionStatusSchema(
            session_id=record.session_id,
            created_at=record.created_at,
            expires_at=record.expires_at,
            expires_in_seconds=max(0, int(remaining)),
            document_count=SessionService.count_documents(db, record),
            chunk_count=SessionService.count_chunks(db, record),
        )
