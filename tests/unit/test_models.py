from sqlalchemy.dialects import mysql

from src.models.chunk import ChunkModel, ChunkStatus
from src.models.document import ChunkMode, DocumentModel


def test_chunk_mode_values():
    assert {m.value for m in ChunkMode} == {"page", "recursive"}


def test_chunk_status_values():
    assert {s.value for s in ChunkStatus} == {"original", "edited", "manual"}


def test_chunk_metadata_maps_to_metadata_column():
    assert (
        ChunkModel.__table__.c["metadata"]
        is ChunkModel.chunk_metadata.property.columns[0]
    )


def _is_unsigned_bigint(column) -> bool:
    impl = column.type.dialect_impl(mysql.dialect())
    return isinstance(impl, mysql.BIGINT) and impl.unsigned


def test_primary_and_foreign_keys_are_bigint_unsigned():
    for table in (DocumentModel.__table__, ChunkModel.__table__):
        assert _is_unsigned_bigint(table.c.id)
        assert _is_unsigned_bigint(table.c.session_id)
    assert _is_unsigned_bigint(ChunkModel.__table__.c.document_id)


def test_public_ids_are_char36():
    for column in (
        DocumentModel.__table__.c.document_id,
        ChunkModel.__table__.c.chunk_id,
    ):
        assert column.type.length == 36
        assert column.unique
