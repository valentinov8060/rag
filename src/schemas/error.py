from pydantic import BaseModel, Field


class ErrorDetailSchema(BaseModel):
    code: str = Field(
        ..., description="Machine-readable error code", examples=["SESSION_EXPIRED"]
    )
    message: str = Field(
        ..., description="Human-readable message", examples=["Session has expired."]
    )


class ErrorResponseSchema(BaseModel):
    """Shared error body returned by every endpoint."""

    error: ErrorDetailSchema = Field(..., description="Error details")
