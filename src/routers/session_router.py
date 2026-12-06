from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.controllers.session_controller import SessionController
from src.database.connection import get_db
from src.schemas.session import SessionResponseSchema

router = APIRouter(prefix="/api/v1", tags=["Sessions"])


@router.post(
    "/session",
    response_model=SessionResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new session",
    description="Creates a session that expires 30 minutes after creation.",
    responses={500: {"description": "Internal server error"}},
)
def create_session(db: Session = Depends(get_db)):
    return SessionController.create_new_session(db)
