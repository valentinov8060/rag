import enum
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CHAR,
    JSON,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.base import Base
from src.models.document import BigIntUnsigned
from src.models.session import UTCDateTime

if TYPE_CHECKING:
    from src.models.document import DocumentModel
    from src.models.session import SessionModel


class ChunkStatus(enum.Enum):
    """Provenance of a chunk."""

    ORIGINAL = "original"
    EDITED = "edited"
    MANUAL = "manual"


class ChunkModel(Base):
    __tablename__ = "chunks"
    __table_args__ = (
        Index("ix_chunks_session_id_order_index", "session_id", "order_index"),
    )

    id: Mapped[int] = mapped_column(
        BigIntUnsigned, primary_key=True, autoincrement=True
    )
    chunk_id: Mapped[str] = mapped_column(CHAR(36), unique=True, nullable=False)
    session_id: Mapped[int] = mapped_column(
        BigIntUnsigned,
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Null for manual chunks that have no source document.
    document_id: Mapped[int | None] = mapped_column(
        BigIntUnsigned, ForeignKey("documents.id", ondelete="CASCADE"), nullable=True
    )
    page: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    # `metadata` is reserved on declarative classes, so only the attribute is renamed.
    chunk_metadata: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)
    status: Mapped[ChunkStatus] = mapped_column(
        Enum(ChunkStatus, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    session: Mapped["SessionModel"] = relationship(back_populates="chunks")
    document: Mapped["DocumentModel | None"] = relationship(back_populates="chunks")
