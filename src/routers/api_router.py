from fastapi import APIRouter

from src.routers.session_router import router as session_router

api_router = APIRouter()
api_router.include_router(session_router)
