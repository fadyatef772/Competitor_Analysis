"""Brand analytics endpoints."""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query
from supabase import AsyncClient

from app.db.repositories.brands import BrandsRepository
from app.db.repositories.posts import PostsRepository
from app.dependencies.auth import CurrentUser, get_current_user, get_user_db
from app.schemas.brands import (
    BrandResponse,
    MarketOverviewResponse,
    TopBrandsResponse,
)

router = APIRouter(prefix="/api/brands", tags=["brands"])


@router.get("/top", response_model=TopBrandsResponse)
async def top_brands(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    category: str = Query(..., pattern="^(men|women)$"),
    job_id: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=50),
) -> TopBrandsResponse:
    """Top brands by score for a category. Optionally scoped to one job."""
    repo = BrandsRepository(db)
    brands = await repo.list_top(
        user_id=user.id, category=category, job_id=job_id, limit=limit
    )
    return TopBrandsResponse(
        category=category,
        brands=[BrandResponse.model_validate(b) for b in brands],
        job_id=job_id,
    )


@router.get("/market-overview", response_model=MarketOverviewResponse)
async def market_overview(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    category: str = Query(..., pattern="^(men|women)$"),
    job_id: Optional[str] = Query(None),
) -> MarketOverviewResponse:
    repo = BrandsRepository(db)
    overview = await repo.market_overview(
        user_id=user.id, category=category, job_id=job_id
    )
    return MarketOverviewResponse.model_validate(overview)


@router.get("/{username}", response_model=BrandResponse)
async def get_brand(
    username: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    job_id: Optional[str] = Query(None),
) -> BrandResponse:
    repo = BrandsRepository(db)
    brand = await repo.get_by_username(
        user_id=user.id, username=username, job_id=job_id
    )
    return BrandResponse.model_validate(brand)


@router.get("/{username}/posts")
async def brand_posts(
    username: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    limit: int = Query(20, ge=1, le=100),
):
    """Recent posts for a brand."""
    brands_repo = BrandsRepository(db)
    brand = await brands_repo.get_by_username(user_id=user.id, username=username)
    posts_repo = PostsRepository(db)
    posts = await posts_repo.list_for_brand(
        user_id=user.id, brand_id=brand["id"], limit=limit
    )
    return {"username": username, "posts": posts}
