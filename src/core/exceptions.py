from fastapi import status


class AppError(Exception):
    """Known application error rendered with the shared error format.

    Carries a machine-readable ``code``, a human ``message`` and the HTTP
    ``status_code`` so every endpoint returns the same JSON shape.
    """

    def __init__(
        self,
        code: str = "INTERNAL_ERROR",
        message: str = "Internal server error",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class SessionCreationError(AppError):
    """Raised when a session could not be persisted."""


class SessionNotFoundError(AppError):
    """Raised when no session matches the given public ID."""

    def __init__(self) -> None:
        super().__init__(
            "SESSION_NOT_FOUND", "Session not found.", status.HTTP_404_NOT_FOUND
        )


class SessionExpiredError(AppError):
    """Raised when the session exists but its lifetime has ended."""

    def __init__(self) -> None:
        super().__init__(
            "SESSION_EXPIRED", "Session has expired.", status.HTTP_410_GONE
        )
