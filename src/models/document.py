import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CHAR, BigInteger, Boolean, Enum, ForeignKey, Integer, String
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.base import Base
from src.models.session import UTCDateTime

if TYPE_CHECKING:
    from src.models.chunk import ChunkModel
    from src.models.session import SessionModel

# Same definition as the sessions PK so foreign keys have an identical type.
BigIntUnsigned = BigInteger().with_variant(mysql.BIGINT(unsigned=True), "mysql")


class ChunkMode(enum.Enum):
    """How a document was split into chunks."""

    PAGE = "page"
    RECURSIVE = "recursive"


class DocumentModel(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(
        BigIntUnsigned, primary_key=True, autoincrement=True
    )
    document_id: Mapped[str] = mapped_column(CHAR(36), unique=True, nullable=False)
    # Unique: at the database level a session may hold at most one file.
    session_id: Mapped[int] = mapped_column(
        BigIntUnsigned,
        ForeignKey("sessions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    chunk_mode: Mapped[ChunkMode] = mapped_column(
        Enum(ChunkMode, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    max_chars: Mapped[int] = mapped_column(Integer, nullable=False)
    overlap_chars: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)

    session: Mapped["SessionModel"] = relationship(back_populates="document")
    chunks: Mapped[list["ChunkModel"]] = relationship(
        back_populates="document", passive_deletes=True
    )
