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
