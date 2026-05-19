"""JWT verification for Supabase-issued tokens."""

from functools import lru_cache
from typing import Any, Dict

import httpx
from jose import JWTError, jwk, jwt

from app.core.config import get_settings
from app.core.exceptions import AuthError


@lru_cache(maxsize=1)
def _fetch_jwks() -> tuple:
    """Fetch and cache JWKS public keys from Supabase. Cached for process lifetime."""
    settings = get_settings()
    url = settings.supabase_url.rstrip("/") + "/auth/v1/.well-known/jwks.json"
    try:
        with httpx.Client(timeout=10) as client:
            resp = client.get(url)
            resp.raise_for_status()
        return tuple(resp.json().get("keys", []))
    except Exception as exc:
        raise AuthError("Failed to fetch Supabase JWKS", details={"reason": str(exc)})


def _try_es256(token: str) -> Dict[str, Any] | None:
    """Attempt ES256 verification against every key in the JWKS. Returns payload or None."""
    try:
        for key_data in _fetch_jwks():
            if key_data.get("alg") != "ES256":
                continue
            try:
                public_key = jwk.construct(key_data, algorithm="ES256").public_key()
                return jwt.decode(
                    token,
                    public_key,
                    algorithms=["ES256"],
                    audience="authenticated",
                    options={"verify_aud": True},
                )
            except JWTError:
                continue
    except AuthError:
        raise
    except Exception:
        pass
    return None


def decode_supabase_jwt(token: str) -> Dict[str, Any]:
    """
    Verify and decode a Supabase access token.

    Tries ES256 via JWKS first (new Supabase default since 2024), then falls
    back to HS256 with SUPABASE_JWT_SECRET for legacy HS256 projects.
    Raises AuthError for any invalid / expired token.
    """
    settings = get_settings()

    payload = _try_es256(token)
    if payload is not None:
        if "sub" not in payload:
            raise AuthError("Token missing subject claim")
        return payload

    secret = settings.supabase_jwt_secret
    if secret:
        try:
            payload = jwt.decode(
                token,
                secret,
                algorithms=["HS256"],
                audience="authenticated",
                options={"verify_aud": True},
            )
        except JWTError as exc:
            raise AuthError("Invalid or expired token", details={"reason": str(exc)})
        if "sub" not in payload:
            raise AuthError("Token missing subject claim")
        return payload

    raise AuthError("Invalid or expired token")
