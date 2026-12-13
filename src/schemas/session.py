from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SessionResponseSchema(BaseModel):
    session_id: str = Field(..., description="Unique UUID session identifier")
    created_at: datetime = Field(..., description="UTC creation timestamp")
    expires_at: datetime = Field(..., description="UTC expiration timestamp")
    expires_in_seconds: int = Field(..., description="Remaining lifetime in seconds")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "session_id": "8e03978e-40d5-43e8-bc93-6894a57f9324",
                "created_at": "2026-12-02T04:00:00Z",
                "expires_at": "2026-12-02T04:30:00Z",
                "expires_in_seconds": 1800,
            }
        },
    )


class SessionStatusSchema(SessionResponseSchema):
    """Status of an existing session, including document/chunk stats."""

    session_id: str = Field(
        ...,
        description="Public UUID of the session",
        examples=["8e03978e-40d5-43e8-bc93-6894a57f9324"],
    )
    created_at: datetime = Field(
        ..., description="UTC creation timestamp", examples=["2026-12-02T04:00:00Z"]
    )
    expires_at: datetime = Field(
        ..., description="UTC expiration timestamp", examples=["2026-12-02T04:30:00Z"]
    )
    expires_in_seconds: int = Field(
        ...,
        ge=0,
        description="Remaining lifetime in seconds (never negative)",
        examples=[1795],
    )
    document_count: int = Field(
        ..., ge=0, description="Number of documents in the session", examples=[0]
    )
    chunk_count: int = Field(
        ..., ge=0, description="Number of chunks in the session", examples=[0]
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "session_id": "8e03978e-40d5-43e8-bc93-6894a57f9324",
                "created_at": "2026-12-02T04:00:00Z",
                "expires_at": "2026-12-02T04:30:00Z",
                "expires_in_seconds": 1795,
                "document_count": 0,
                "chunk_count": 0,
            }
        },
    )
