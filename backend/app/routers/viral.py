"""Viral intelligence API — gallery, hooks, reverse engineering."""

from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, Query
from supabase import AsyncClient

from app.db.repositories.hooks import HooksRepository
from app.db.repositories.viral_posts import ViralPostsRepository
from app.dependencies.auth import CurrentUser, get_current_user, get_user_db
from app.services.intelligence.reverse_engineer import ReverseEngineer

router = APIRouter(prefix="/api/viral", tags=["viral"])


@router.get("/gallery")
async def viral_gallery(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    sort_by: str = Query("viral_score", pattern="^(viral_score|engagement_score|likes|comments_count|posted_at)$"),
    hook_type: Optional[str] = None,
    username: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """Viral posts gallery with sorting and filtering."""
    repo = ViralPostsRepository(db)
    posts = await repo.gallery(
        user_id=user.id,
        sort_by=sort_by,
        limit=limit,
        offset=offset,
        hook_type=hook_type,
        username=username,
    )
    return {"posts": posts, "total": len(posts)}


@router.get("/gallery/hook-distribution")
async def hook_distribution(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    """Count of viral posts per hook type."""
    repo = ViralPostsRepository(db)
    distribution = await repo.hook_type_distribution(user_id=user.id)
    return {"distribution": distribution}


@router.get("/hooks")
async def list_hooks(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    hook_type: Optional[str] = None,
    niche: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Hook library — categorized, sortable by virality signal."""
    repo = HooksRepository(db)
    hooks = await repo.list_hooks(
        user_id=user.id,
        hook_type=hook_type,
        niche=niche,
        limit=limit,
        offset=offset,
    )
    return {"hooks": hooks, "total": len(hooks)}


@router.get("/hooks/by-type")
async def hooks_by_type(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    limit_per_type: int = Query(3, ge=1, le=10),
):
    """Top hooks grouped by type — for the hook library UI."""
    repo = HooksRepository(db)
    grouped = await repo.top_by_type(user_id=user.id, limit_per_type=limit_per_type)
    return {"hooks_by_type": grouped}


@router.post("/hooks/{hook_id}/variations")
async def generate_variations(
    hook_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    count: int = Query(5, ge=1, le=10),
):
    """Generate AI hook variations via Claude Haiku."""
    hooks_repo = HooksRepository(db)
    hooks = await hooks_repo.list_hooks(user_id=user.id, limit=200)
    hook = next((h for h in hooks if h["id"] == hook_id), None)
    if not hook:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Hook not found")

    re_engine = ReverseEngineer()
    variations = await re_engine.generate_hook_variations(
        hook_text=hook.get("hook_text", ""),
        hook_type=hook.get("hook_type", "direct"),
        niche=hook.get("niche", "fashion"),
        count=count,
    )
    await hooks_repo.update_variations(hook_id, variations)
    return {"hook_id": hook_id, "variations": variations}


@router.post("/reverse-engineer")
async def reverse_engineer_post(
    post_data: dict,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    """
    Reverse-engineer a post on demand.
    Body: { post_id?, caption, likes, comments_count, engagement_rate, is_video, username }
    """
    re_engine = ReverseEngineer()
    analysis = await re_engine.reverse_engineer_post(post_data)
    return {"analysis": analysis}
