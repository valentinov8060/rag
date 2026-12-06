from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.config.settings import settings
from src.core.exceptions import AppError
from src.core.logging import logger, setup_logging
from src.routers.api_router import api_router

INTERNAL_ERROR = {"detail": "Internal server error"}


def create_app() -> FastAPI:
    setup_logging()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="MVC-oriented Session API with MySQL and SQLAlchemy",
    )
    app.include_router(api_router)

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=INTERNAL_ERROR
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error", exc_info=exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=INTERNAL_ERROR
        )

    return app


app = create_app()
