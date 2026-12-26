"""Stateless JWT verification against Better Auth's JWKS endpoint."""

from dataclasses import dataclass

import jwt
from jwt import PyJWKClient
from jwt.exceptions import InvalidTokenError, PyJWKClientError

from app.core.config import settings
from app.core.exceptions import UnauthorizedError

# Better Auth's JWT plugin signs with EdDSA by default; allow common asymmetric schemes.
_ALLOWED_ALGORITHMS = ["EdDSA", "RS256", "ES256"]

# Singleton client caches public keys so FastAPI does not call Next.js on every request.
_jwks_client = PyJWKClient(
    settings.better_auth_jwks_url,
    cache_keys=True,
    lifespan=3600,
)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Verified identity extracted from a Better Auth JWT payload."""

    user_id: str
    email: str | None
    role: str


def verify_access_token(
    token: str,
    jwks_client: PyJWKClient | None = None,
) -> AuthenticatedUser:
    """Verify a Better Auth JWT using its published JWKS public keys.

    Args:
        token: Raw Bearer token string extracted from the Authorization header.
        jwks_client: Optional ``PyJWKClient`` override for isolated unit testing.

    Returns:
        AuthenticatedUser: Verified user ID, optional email, and authorization role.

    Raises:
        UnauthorizedError: If the token signature, issuer, audience, expiration,
            or required claims are invalid.
    """
    client = jwks_client or _jwks_client

    try:
        signing_key = client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=_ALLOWED_ALGORITHMS,
            issuer=settings.better_auth_url,
            audience=settings.better_auth_url,
        )
    except (InvalidTokenError, PyJWKClientError) as exc:
        raise UnauthorizedError("Invalid or expired access token.") from exc

    user_id = payload.get("sub")
    if not isinstance(user_id, str) or not user_id.strip():
        raise UnauthorizedError("Token payload is missing required 'sub' claim.")

    raw_email = payload.get("email")
    email = raw_email if isinstance(raw_email, str) else None

    # Default to least-privilege role when the JWT omits a custom role claim.
    raw_role = payload.get("role")
    role = raw_role.lower() if isinstance(raw_role, str) and raw_role.strip() else "user"

    return AuthenticatedUser(user_id=user_id, email=email, role=role)