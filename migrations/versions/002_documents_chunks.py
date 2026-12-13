"""add documents and chunks tables

Revision ID: 002_documents_chunks
Revises: 001_sessions
Create Date: 2026-12-13 22:00:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "002_documents_chunks"
down_revision = "001_sessions"
branch_labels = None
depends_on = None

BIGINT_U = mysql.BIGINT(unsigned=True)


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", BIGINT_U, autoincrement=True, nullable=False),
        sa.Column("document_id", sa.CHAR(length=36), nullable=False),
        sa.Column("session_id", BIGINT_U, nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False),
        sa.Column("is_sample", sa.Boolean(), nullable=False),
        sa.Column(
            "chunk_mode", sa.Enum("page", "recursive", name="chunkmode"), nullable=False
        ),
        sa.Column("max_chars", sa.Integer(), nullable=False),
        sa.Column("overlap_chars", sa.Integer(), nullable=False),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["sessions.id"],
            name="fk_documents_session_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", name="uq_documents_document_id"),
        # One file per session, enforced by the database.
        sa.UniqueConstraint("session_id", name="uq_documents_session_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.create_table(
        "chunks",
        sa.Column("id", BIGINT_U, autoincrement=True, nullable=False),
        sa.Column("chunk_id", sa.CHAR(length=36), nullable=False),
        sa.Column("session_id", BIGINT_U, nullable=False),
        sa.Column("document_id", BIGINT_U, nullable=True),
        sa.Column("page", sa.Integer(), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column(
            "status",
            sa.Enum("original", "edited", "manual", name="chunkstatus"),
            nullable=False,
        ),
        sa.Column("created_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.Column("updated_at", mysql.DATETIME(fsp=6), nullable=False),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["sessions.id"],
            name="fk_chunks_session_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            name="fk_chunks_document_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("chunk_id", name="uq_chunks_chunk_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.create_index("ix_chunks_session_id", "chunks", ["session_id"])
    op.create_index("ix_chunks_page", "chunks", ["page"])
    op.create_index(
        "ix_chunks_session_id_order_index", "chunks", ["session_id", "order_index"]
    )


def downgrade() -> None:
    # Children first: chunks reference documents.
    op.drop_table("chunks")
    op.drop_table("documents")
