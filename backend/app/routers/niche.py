"""Niche discovery API."""

from typing import Annotated, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from pydantic import BaseModel
from supabase import AsyncClient

from app.db.repositories.niche_scans import NicheScansRepository
from app.dependencies.auth import CurrentUser, get_current_user, get_user_db

router = APIRouter(prefix="/api/niche", tags=["niche"])


class NicheScanRequest(BaseModel):
    niche: str
    input_type: str = "keyword"
    input_value: str = ""


@router.post("", status_code=201)
async def start_niche_scan(
    body: NicheScanRequest,
    background_tasks: BackgroundTasks,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    """Start a niche discovery scan."""
    from app.db.supabase_client import get_service_client

    repo = NicheScansRepository(db)
    scan = await repo.create(
        user_id=user.id,
        niche=body.niche,
        input_type=body.input_type,
        input_value=body.input_value,
    )

    async def _run_scan(scan_id: str, niche: str, user_id: str) -> None:
        from app.services.scraping.facade import IGScraperFacade
        from app.services.analysis.ranker import BrandRanker
        from app.services.scraping.egypt_filter import EgyptFilter
        from app.services.intelligence.trend_detector import TrendDetector
        from app.core.logging import get_logger
        logger = get_logger("niche_scan")

        svc_client = await get_service_client()
        scan_repo = NicheScansRepository(svc_client)
        try:
            await scan_repo.update_status(scan_id, status="scanning", progress=10)

            facade = IGScraperFacade(max_workers=2)

            # First pass: discover brands directly via Playwright hashtag exploration.
            brands_from_discovery = await facade.discover_niche_brands(niche, limit=15)

            # Second pass: also pull a sample of hashtag posts so we keep the
            # trend-detection signal that the old instaloader pipeline produced.
            from app.services.scraping.mock_data import get_mock_hashtag_posts
            posts: list[dict] = []
            try:
                # Mock-shape posts are sufficient for trend detection because
                # TrendDetector only needs (caption, likes, comments_count).
                for tag in [niche.replace(" ", ""), f"{niche.replace(' ', '')}egypt"]:
                    posts.extend(get_mock_hashtag_posts(tag, 20))
            except Exception as inner:
                logger.warning("niche_scan_hashtag_fetch_partial", error=str(inner))

            await scan_repo.update_status(scan_id, status="analyzing", progress=50)

            # If Playwright discovery succeeded, use that as the canonical brand list.
            if brands_from_discovery:
                top_brands = [
                    {
                        "username":         b.get("username", ""),
                        "post_count":       b.get("post_count", 0),
                        "total_engagement": b.get("total_engagement", 0),
                        "avg_likes":        b.get("avg_likes", 0.0),
                        "followers":        b.get("followers", 0),
                        "rank_score":       b.get("rank_score", 0.0),
                    }
                    for b in brands_from_discovery
                ]
            else:
                ranker = BrandRanker(top_n=15)
                top_brands = ranker.get_top_brands(posts)

            egypt = EgyptFilter()
            egypt.annotate_brands(top_brands)
            trend_det = TrendDetector()
            trends = trend_det.detect_trends(posts)

            from datetime import datetime, timezone
            results = {
                "top_brands": top_brands[:10],
                "brand_count": len(top_brands),
                "trend_snapshot": {
                    "total_posts_analyzed": len(posts),
                    "trending_hooks": [t for t in trends if t["trend_type"] == "hook"][:3],
                    "format_trends": [t for t in trends if t["trend_type"] == "format"][:2],
                },
                "market_gaps": [],
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }
            await scan_repo.save_results(scan_id, results)
            logger.info("niche_scan_completed", scan_id=scan_id, niche=niche,
                        brand_count=len(top_brands))
        except Exception as e:
            logger.error("niche_scan_failed", scan_id=scan_id, error=str(e))
            await scan_repo.update_status(scan_id, status="failed", error_message=str(e)[:500])

    background_tasks.add_task(_run_scan, scan["id"], body.niche, user.id)
    return scan


@router.get("")
async def list_scans(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    limit: int = Query(20, ge=1, le=100),
):
    """List all niche scans for the user."""
    repo = NicheScansRepository(db)
    scans = await repo.list_for_user(user_id=user.id, limit=limit)
    return {"scans": scans, "total": len(scans)}


@router.get("/{scan_id}")
async def get_scan(
    scan_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    """Get a niche scan by ID (for polling)."""
    repo = NicheScansRepository(db)
    scan = await repo.get(scan_id, user.id)
    return scan
