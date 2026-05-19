"""Trend alerts API."""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query
from supabase import AsyncClient

from app.db.repositories.trends import TrendsRepository
from app.dependencies.auth import CurrentUser, get_current_user, get_user_db

router = APIRouter(prefix="/api/trends", tags=["trends"])


@router.get("")
async def list_trends(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    unread_only: bool = False,
    limit: int = Query(30, ge=1, le=100),
):
    """List trend alerts sorted by velocity score."""
    repo = TrendsRepository(db)
    alerts = await repo.list_for_user(user_id=user.id, unread_only=unread_only, limit=limit)
    unread_count = await repo.unread_count(user_id=user.id)
    return {"alerts": alerts, "unread_count": unread_count}


@router.patch("/{alert_id}/read")
async def mark_trend_read(
    alert_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    """Mark a single trend alert as read."""
    repo = TrendsRepository(db)
    await repo.mark_read(user_id=user.id, alert_id=alert_id)
    return {"status": "ok"}


@router.post("/mark-all-read")
async def mark_all_read(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    """Mark all trend alerts as read."""
    repo = TrendsRepository(db)
    await repo.mark_all_read(user_id=user.id)
    return {"status": "ok"}
