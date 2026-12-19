import os
import logging
from typing import Optional
import jwt
from fastapi import HTTPException

from .database import db

logger = logging.getLogger("techmyst.auth")

_JWKS_CLIENTS: dict[str, jwt.PyJWKClient] = {}


def is_auth_configured() -> bool:
    """Return True only when server-side Supabase JWT verification is configured."""
    if os.getenv("SUPABASE_JWT_SECRET"):
        return True
    if os.getenv("SUPABASE_URL") and db.use_supabase and db.supabase_client is not None:
        return True
    return False


def _decode_supabase_jwt(token: str) -> str:
    """Verify a Supabase JWT signature & claims and return the user UUID ('sub')."""
    jwt_secret = os.getenv("SUPABASE_JWT_SECRET")
    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")

    payload = None
    if jwt_secret:
        payload = jwt.decode(
            token,
            jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
    elif supabase_url and db.use_supabase and db.supabase_client is not None:
        # Try JWKS verification first (for RS256/ES256 Supabase projects)
        try:
            jwks_url = f"{supabase_url}/auth/v1/.well-known/jwks.json"
            client = _JWKS_CLIENTS.get(jwks_url)
            if client is None:
                client = jwt.PyJWKClient(jwks_url)
                _JWKS_CLIENTS[jwks_url] = client
            signing_key = client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                audience="authenticated",
            )
        except Exception:
            # Fallback to Supabase Auth API verification
            user_resp = db.supabase_client.auth.get_user(token)
            user = getattr(user_resp, "user", None)
            user_id = getattr(user, "id", None)
            if user_id:
                return str(user_id)
            raise jwt.InvalidTokenError("Supabase token verification failed")
    else:
        raise RuntimeError("Authentication is not configured.")

    sub = payload.get("sub") if isinstance(payload, dict) else None
    if not sub:
        raise jwt.InvalidTokenError("Token missing subject ('sub') claim.")
    return str(sub)


def verify_bearer_token(authorization: Optional[str], required: bool = True) -> Optional[str]:
    """Extract and verify a Supabase Bearer JWT.

    - If Supabase auth is NOT configured:
      - required=True -> raises HTTP 503 (user-bound feature disabled)
      - required=False -> returns None (ignores client Authorization header)
    - If Supabase auth IS configured:
      - validates the JWT signature and returns the verified user_id ('sub')
      - raises HTTP 401 on invalid/expired tokens (or missing token when required=True)
    """
    if not is_auth_configured():
        if required:
            raise HTTPException(
                status_code=503,
                detail="User authentication is not configured on this server; user-bound features are disabled.",
            )
        return None

    if not authorization or not authorization.startswith("Bearer "):
        if required:
            raise HTTPException(status_code=401, detail="Missing or invalid authentication token.")
        return None

    token = authorization.split(" ", 1)[1].strip()
    if not token:
        if required:
            raise HTTPException(status_code=401, detail="Missing or invalid authentication token.")
        return None

    try:
        return _decode_supabase_jwt(token)
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning(f"Auth: JWT verification failed: {exc}")
        raise HTTPException(status_code=401, detail="Invalid or expired authentication token.")
