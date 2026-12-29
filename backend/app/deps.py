"""FastAPI dependency injection helpers for database sessions and auth guards."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import AuthenticatedUser, verify_access_token

# auto_error=False lets us raise our own domain UnauthorizedError consistently.
_bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> AuthenticatedUser:
    """Extract and verify the Better Auth Bearer token from the request.

    Args:
        credentials: Parsed Authorization header credentials supplied by FastAPI.

    Returns:
        AuthenticatedUser: Verified identity extracted from the JWT payload.

    Raises:
        UnauthorizedError: If the Bearer header is missing or the token is invalid.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing Bearer access token.")

    return verify_access_token(credentials.credentials)


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]


def require_admin(current_user: CurrentUser) -> AuthenticatedUser:
    """Restrict access to endpoints reserved for Admin (expert) users.

    Args:
        current_user: Authenticated identity resolved by ``get_current_user``.

    Returns:
        AuthenticatedUser: The verified admin user identity.

    Raises:
        ForbiddenError: If the authenticated user does not hold the ``admin`` role.
    """
    if current_user.role != "admin":
        raise ForbiddenError("Admin access is required for this resource.")

    return current_user


AdminUser = Annotated[AuthenticatedUser, Depends(require_admin)]