from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CHAR, BigInteger, DateTime, Dialect
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from src.database.base import Base

if TYPE_CHECKING:
    from src.models.chunk import ChunkModel
    from src.models.document import DocumentModel


class UTCDateTime(TypeDecorator):
    """DATETIME(6) stored as naive UTC; always returned timezone-aware (UTC)."""

    impl = DateTime
    cache_ok = True

    def load_dialect_impl(self, dialect: Dialect):
        return dialect.type_descriptor(mysql.DATETIME(fsp=6))

    def process_bind_param(self, value: datetime | None, dialect: Dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Naive datetime is not allowed; use timezone-aware UTC")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Dialect):
        if value is None:
            return None
        return value.replace(tzinfo=UTC)


class SessionModel(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(mysql.BIGINT(unsigned=True), "mysql"),
        primary_key=True,
        autoincrement=True,
    )
    session_id: Mapped[str] = mapped_column(CHAR(36), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, index=True
    )

    # passive_deletes: MySQL's ON DELETE CASCADE removes children, not SQLAlchemy.
    document: Mapped["DocumentModel | None"] = relationship(
        back_populates="session", passive_deletes=True, uselist=False
    )
    chunks: Mapped[list["ChunkModel"]] = relationship(
        back_populates="session", passive_deletes=True
    )
