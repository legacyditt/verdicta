class DomainError(Exception):
    """Base exception for domain/business errors outside the HTTP layer."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class NotFoundError(DomainError):
    """Raised when a requested entity does not exist."""


class ConflictError(DomainError):
    """Raised when an operation conflicts with existing state."""


class UnauthorizedError(DomainError):
    """Raised when authentication fails."""


class ForbiddenError(DomainError):
    """Raised when the current user lacks permission."""
