"""User profile endpoint. Auth (signup/login) happens directly via Supabase from the frontend."""

from typing import Annotated

from fastapi import APIRouter, Depends
from supabase import AsyncClient

from app.dependencies.auth import CurrentUser, get_current_user, get_user_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/me")
async def me(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    """Return the current user's profile row from public.profiles."""
    response = (
        await db.table("profiles")
        .select("*")
        .eq("id", user.id)
        .single()
        .execute()
    )
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "profile": response.data,
    }
