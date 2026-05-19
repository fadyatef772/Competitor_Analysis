"""FastAPI dependencies for authentication and role gating."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header
from supabase import AsyncClient

from app.core.exceptions import AuthError, ForbiddenError
from app.core.security import decode_supabase_jwt
from app.db.supabase_client import get_user_client


@dataclass
class CurrentUser:
    id: str
    email: str | None
    role: str
    access_token: str


async def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser:
    """Verify the Supabase JWT in the Authorization header and return the user."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthError("Missing or invalid Authorization header")

    token = authorization.split(" ", 1)[1].strip()
    payload = decode_supabase_jwt(token)

    return CurrentUser(
        id=payload["sub"],
        email=payload.get("email"),
        role=payload.get("user_metadata", {}).get("role")
              or payload.get("app_metadata", {}).get("role")
              or "user",
        access_token=token,
    )


async def require_admin(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CurrentUser:
    """Gate endpoints to admin role only."""
    if user.role != "admin":
        raise ForbiddenError("Admin role required")
    return user


async def get_user_db(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> AsyncClient:
    """Build a Supabase client scoped to the current user (RLS enforced)."""
    return await get_user_client(user.access_token)
