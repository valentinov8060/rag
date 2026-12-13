from uuid import UUID

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from src.controllers.session_controller import SessionController
from src.database.connection import get_db
from src.schemas.error import ErrorResponseSchema
from src.schemas.session import SessionResponseSchema, SessionStatusSchema

router = APIRouter(prefix="/api/v1", tags=["Sessions"])


@router.post(
    "/sessions",
    response_model=SessionResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new session",
    description="Creates a session that expires 30 minutes after creation.",
    responses={500: {"description": "Internal server error"}},
)
def create_session(db: Session = Depends(get_db)):
    return SessionController.create_new_session(db)


@router.get(
    "/sessions/{session_id}",
    response_model=SessionStatusSchema,
    status_code=status.HTTP_200_OK,
    summary="Get session status",
    description=(
        "Returns the session's remaining lifetime and document/chunk counts. "
        "An expired session returns `410 SESSION_EXPIRED`; an unknown one "
        "returns `404 SESSION_NOT_FOUND`."
    ),
    responses={
        404: {"model": ErrorResponseSchema, "description": "Session not found"},
        410: {"model": ErrorResponseSchema, "description": "Session has expired"},
        422: {"model": ErrorResponseSchema, "description": "Invalid session_id"},
    },
)
def get_session(
    session_id: UUID = Path(
        ...,
        description="Public UUID of the session",
        examples=["8e03978e-40d5-43e8-bc93-6894a57f9324"],
    ),
    db: Session = Depends(get_db),
):
    return SessionController.get_session_status(db, str(session_id))
