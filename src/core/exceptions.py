class AppError(Exception):
    """Base class for known application errors."""


class SessionCreationError(AppError):
    """Raised when a session could not be persisted."""
