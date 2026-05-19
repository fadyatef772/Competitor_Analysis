"""
Async scraping pipeline.

Orchestrates: hashtag scrape → rank → Egypt filter → deep scrape
              → engagement + sentiment analysis → insights → persist.

After persisting brands/posts/comments it fans out to intelligence tables:
  - viral_posts   (per-post viral scores + DNA)
  - hook_library  (extracted hooks across all brands)
  - trend_alerts  (detected trends from the full scrape)

Runs in a FastAPI BackgroundTask. Each stage updates job progress so the
frontend can poll status.
"""

from typing import Any, Dict, List, Optional

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.repositories.brands import BrandsRepository
from app.db.repositories.cache import CacheRepository
from app.db.repositories.hooks import HooksRepository
from app.db.repositories.jobs import JobsRepository
from app.db.repositories.posts import PostsRepository
from app.db.repositories.trends import TrendsRepository
from app.db.repositories.viral_posts import ViralPostsRepository
from app.db.supabase_client import get_service_client
from app.services.analysis.content_dna import analyze_post_dna
from app.services.analysis.engagement import EngagementAnalyzer
from app.services.analysis.hook_extractor import HookExtractor, build_hook_framework
from app.services.analysis.ranker import BrandRanker
from app.services.analysis.sentiment import SentimentAnalyzer
from app.services.analysis.viral_scorer import ViralScorer
from app.services.insights.generator import InsightsGenerator
from app.services.intelligence.trend_detector import TrendDetector
from app.services.scraping.egypt_filter import EgyptFilter
from app.services.scraping.instagram_scraper import InstagramScraper

logger = get_logger("pipeline")


async def run_pipeline(job_id: str, user_id: str) -> None:
    """
    Execute the full pipeline for a job. Errors are caught and the job is
    marked as failed; we never let the BackgroundTask crash the worker.
    """
    settings = get_settings()
    client = await get_service_client()
    jobs_repo = JobsRepository(client)
    brands_repo = BrandsRepository(client)
    posts_repo = PostsRepository(client)
    cache_repo = CacheRepository(client)

    try:
        job = await jobs_repo.get(job_id)
        category = job["category"]
        hashtags = job.get("hashtags") or _default_hashtags(category, settings)

        await jobs_repo.update_status(job_id, status="scraping_hashtags", progress=5)

        scraper = InstagramScraper(cache=cache_repo)
        ranker = BrandRanker(top_n=10)
        egypt = EgyptFilter()
        engagement_analyzer = EngagementAnalyzer()
        sentiment_analyzer = SentimentAnalyzer()
        insights_gen = InsightsGenerator()
        viral_scorer = ViralScorer()
        hook_extractor = HookExtractor()
        trend_detector = TrendDetector()

        # ── Stage 1: hashtag posts ─────────────────────────────────────────
        posts = await scraper.scrape_hashtags(
            hashtags,
            limit_per_hashtag=settings.hashtag_posts_limit,
        )
        if not posts:
            await jobs_repo.update_status(
                job_id, status="failed",
                error_message="No posts collected from hashtags",
            )
            return

        await jobs_repo.update_status(job_id, status="ranking", progress=30)

        # ── Stage 2: rank brands ───────────────────────────────────────────
        top_brands = ranker.get_top_brands(posts)
        if not top_brands:
            await jobs_repo.update_status(
                job_id, status="failed", error_message="No brands identified",
            )
            return

        await jobs_repo.update_status(job_id, status="filtering", progress=45)

        # ── Stage 3: Egypt filter ──────────────────────────────────────────
        for b in top_brands:
            b["sample_captions"] = [
                p.get("caption", "") for p in b.get("sample_posts", [])[:5]
            ]
            b["biography"] = ""
        egypt.annotate_brands(top_brands)

        passed = [b for b in top_brands if b.get("is_egypt")]
        if not passed:
            logger.warning("egypt_filter_empty_keeping_all", count=len(top_brands))
            passed = top_brands

        await jobs_repo.update_status(job_id, status="deep_scraping", progress=55)

        # ── Stage 4: deep scrape profiles ──────────────────────────────────
        profiles: Dict[str, Optional[Dict[str, Any]]] = {}
        for i, brand in enumerate(passed, 1):
            profiles[brand["username"]] = await scraper.scrape_profile(
                brand["username"],
                post_limit=settings.brand_posts_limit,
                include_comments=True,
            )
            progress = 55 + int((i / len(passed)) * 20)
            await jobs_repo.update_status(job_id, progress=progress)

        await jobs_repo.update_status(job_id, status="analyzing", progress=78)

        # ── Stage 5: analyze + persist core tables ─────────────────────────
        brand_rows: List[Dict[str, Any]] = []
        post_rows: List[Dict[str, Any]] = []
        comment_rows: List[Dict[str, Any]] = []
        # Collect all (brand, posts) pairs for intelligence fan-out
        brand_posts_map: Dict[str, List[Dict[str, Any]]] = {}

        for rank, brand in enumerate(passed, 1):
            username = brand["username"]
            profile = profiles.get(username) or {}
            brand_posts = profile.get("posts", []) or brand.get("sample_posts", [])
            brand_posts_map[username] = brand_posts

            engagement = engagement_analyzer.analyze_brand(profile, brand_posts)
            sentiment = sentiment_analyzer.analyze_brand_comments(brand_posts)
            insight = await insights_gen.generate(brand, engagement, sentiment)

            brand_rows.append({
                "user_id": user_id,
                "job_id": job_id,
                "username": username,
                "full_name": profile.get("full_name"),
                "biography": profile.get("biography", ""),
                "category": category,
                "followers": profile.get("followers", 0),
                "following": profile.get("following", 0),
                "post_count": profile.get("post_count", 0),
                "profile_pic_url": profile.get("profile_pic_url"),
                "is_private": profile.get("is_private", False),
                "is_business": profile.get("is_business", False),
                "score": brand["score"],
                "rank": rank,
                "egypt_score": brand.get("egypt_score", 0),
                "is_egypt": brand.get("is_egypt", False),
                "frequency": brand.get("frequency", 0),
                "total_likes": brand.get("total_likes", 0),
                "total_comments": brand.get("total_comments", 0),
                "total_engagement": brand.get("total_engagement", 0),
                "avg_engagement_rate": engagement.get("avg_engagement_rate", 0),
                "avg_likes_per_post": engagement.get("avg_likes_per_post", 0),
                "posting_frequency": engagement.get("posting_frequency_days"),
                "best_posting_day": engagement.get("best_posting_day"),
                "best_posting_hour": engagement.get("best_posting_hour"),
                "sentiment_summary": sentiment,
                "image_analysis": {},
                "insight": insight,
            })

        saved_brands = await brands_repo.upsert_many(brand_rows)
        brand_id_by_username = {b["username"]: b["id"] for b in saved_brands}

        for brand in passed:
            username = brand["username"]
            profile = profiles.get(username) or {}
            brand_id = brand_id_by_username.get(username)
            if not brand_id:
                continue
            for p in profile.get("posts", []) or []:
                post_rows.append({
                    "user_id": user_id,
                    "brand_id": brand_id,
                    "post_id": p["post_id"],
                    "username": username,
                    "caption": p.get("caption"),
                    "likes": p.get("likes", 0),
                    "comments_count": p.get("comments_count", 0),
                    "image_url": p.get("image_url"),
                    "is_video": p.get("is_video", False),
                    "location": p.get("location"),
                    "posted_at": p.get("timestamp"),
                })

        saved_posts = await posts_repo.upsert_posts(post_rows)
        post_id_by_natural = {
            (p["brand_id"], p["post_id"]): p["id"] for p in saved_posts
        }

        for brand in passed:
            username = brand["username"]
            profile = profiles.get(username) or {}
            brand_id = brand_id_by_username.get(username)
            if not brand_id:
                continue
            for p in profile.get("posts", []) or []:
                db_post_id = post_id_by_natural.get((brand_id, p["post_id"]))
                if not db_post_id:
                    continue
                for c in p.get("comments", []) or []:
                    sentiment_result = sentiment_analyzer.analyze_text(c.get("text", ""))
                    comment_rows.append({
                        "user_id": user_id,
                        "post_id": db_post_id,
                        "commenter": c.get("commenter"),
                        "text": c.get("text"),
                        "sentiment": sentiment_result["label"],
                        "sentiment_score": sentiment_result["score"],
                        "language": sentiment_result["language"],
                        "commented_at": c.get("commented_at"),
                    })

        if comment_rows:
            await posts_repo.insert_comments(comment_rows)

        await jobs_repo.update_status(job_id, status="intelligence", progress=88)

        # ── Stage 6: intelligence fan-out ──────────────────────────────────
        await _extract_and_save_intelligence(
            client=client,
            user_id=user_id,
            category=category,
            brand_posts_map=brand_posts_map,
            profiles=profiles,
            viral_scorer=viral_scorer,
            hook_extractor=hook_extractor,
            trend_detector=trend_detector,
        )

        await jobs_repo.update_status(job_id, status="completed", progress=100)
        logger.info("pipeline_completed", job_id=job_id, brands=len(brand_rows))

    except Exception as e:
        logger.error("pipeline_failed", job_id=job_id, error=str(e), exc_info=True)
        try:
            await jobs_repo.update_status(
                job_id, status="failed", error_message=str(e)[:500],
            )
        except Exception:
            pass


async def _extract_and_save_intelligence(
    *,
    client,
    user_id: str,
    category: str,
    brand_posts_map: Dict[str, List[Dict[str, Any]]],
    profiles: Dict[str, Any],
    viral_scorer: ViralScorer,
    hook_extractor: HookExtractor,
    trend_detector: TrendDetector,
) -> None:
    """
    Extract viral posts, hooks, and trends across all scraped brands and
    persist them to the intelligence tables.
    """
    viral_rows: List[Dict[str, Any]] = []
    hook_rows: List[Dict[str, Any]] = []
    all_posts_flat: List[Dict[str, Any]] = []

    for username, brand_posts in brand_posts_map.items():
        profile = profiles.get(username) or {}
        followers = profile.get("followers", 0) or 0

        sorted_posts = sorted(
            brand_posts,
            key=lambda p: (p.get("likes", 0) or 0) + (p.get("comments_count", 0) or 0),
            reverse=True,
        )
        all_posts_flat.extend(brand_posts)

        # Viral post rows
        for post in sorted_posts[:15]:
            scores = viral_scorer.score_post(post, followers)
            if scores["viral_score"] < 5:
                continue
            dna = analyze_post_dna(post)
            cap_dna = dna.get("caption_dna", {})
            post_id = post.get("post_id", "")
            if not post_id:
                continue
            viral_rows.append({
                "user_id": user_id,
                "post_id": post_id,
                "username": username,
                "caption": post.get("caption"),
                "image_url": post.get("image_url"),
                "is_video": post.get("is_video", False),
                "likes": int(post.get("likes", 0) or 0),
                "comments_count": int(post.get("comments_count", 0) or 0),
                "views": int(post.get("views", 0) or 0),
                "posted_at": post.get("timestamp") or post.get("posted_at"),
                "viral_score": float(scores["viral_score"]),
                "engagement_score": float(scores["engagement_score"]),
                "engagement_rate": float(scores["engagement_rate"]),
                "hook_type": cap_dna.get("hook_type", "direct"),
                "hook_text": (cap_dna.get("hook_text") or "")[:500],
                "emotional_triggers": cap_dna.get("emotions", []),
                "caption_dna": cap_dna,
                "hashtag_dna": dna.get("hashtag_dna", []),
                "design_dna": dna.get("design_dna", {}),
                "category": category,
            })

        # Hook rows (top 3 per type per brand)
        top_hooks = hook_extractor.top_hooks_by_type(sorted_posts[:20])
        for hook_type, hook_list in top_hooks.items():
            for entry in hook_list[:3]:
                hook_text = (entry.get("hook_text") or "").strip()
                if not hook_text or len(hook_text) < 5:
                    continue
                likes = entry.get("likes", 0) or 0
                comments = entry.get("comments_count", 0) or 0
                er = ((likes + comments) / max(followers, 1)) * 100
                virality = min(100.0, (er / 2.5) * 50)
                hook_rows.append({
                    "user_id": user_id,
                    "username": username,
                    "hook_type": hook_type,
                    "hook_text": hook_text,
                    "hook_framework": entry.get("hook_framework") or build_hook_framework(hook_type, hook_text),
                    "emotional_intent": _hook_to_emotion(hook_type),
                    "niche": "fashion",
                    "avg_engagement_rate": round(er, 4),
                    "virality_signal": round(virality, 2),
                    "dedup_key": hook_text[:200],
                })

    # Trend detection across all brands combined
    if all_posts_flat:
        try:
            trends = trend_detector.detect_trends(all_posts_flat, followers=0)
            trend_rows = []
            for t in trends[:8]:
                title = (t.get("title") or "").strip()
                if not title:
                    continue
                trend_rows.append({
                    "user_id": user_id,
                    "category": category,
                    "trend_type": _map_trend_type(t.get("trend_type", "format")),
                    "title": title,
                    "description": t.get("description") or t.get("reason", ""),
                    "evidence": t.get("evidence", []),
                    "velocity_score": float(t.get("velocity_score", 0) or 0),
                    "momentum": _map_momentum(t.get("momentum", "rising")),
                    "pct_change_7d": float(t.get("pct_change_7d", 0) or 0),
                })
            if trend_rows:
                trends_repo = TrendsRepository(client)
                await trends_repo.insert_deduped(trend_rows)
        except Exception as e:
            logger.warning("trends_extraction_failed", error=str(e))

    if viral_rows:
        try:
            vp_repo = ViralPostsRepository(client)
            await vp_repo.upsert_many(viral_rows)
            logger.info("viral_posts_from_job_saved", count=len(viral_rows))
        except Exception as e:
            logger.warning("viral_posts_save_failed", error=str(e))

    if hook_rows:
        try:
            hooks_repo = HooksRepository(client)
            await hooks_repo.upsert_many(hook_rows)
            logger.info("hooks_from_job_saved", count=len(hook_rows))
        except Exception as e:
            logger.warning("hooks_save_failed", error=str(e))


def _default_hashtags(category: str, settings) -> List[str]:
    return (
        settings.default_hashtags_men if category == "men"
        else settings.default_hashtags_women
    )


_TREND_TYPE_MAP = {
    "hook": "hook", "format": "format", "hashtag": "hashtag",
    "design": "design", "creator": "creator", "niche": "niche",
    "audience": "audience", "video": "format", "cultural": "niche",
}

_MOMENTUM_MAP = {
    "rising": "rising", "peak": "peak", "declining": "declining",
    "new": "new", "accelerating": "rising", "stable": "rising",
}

_HOOK_EMOTION_MAP = {
    "curiosity": "intrigue", "emotional": "resonance", "social_proof": "trust",
    "storytelling": "empathy", "urgency": "fomo", "exclusivity": "status",
    "transformation": "hope", "question": "engagement", "controversy": "shock",
    "direct": "clarity",
}


def _map_trend_type(raw: str) -> str:
    return _TREND_TYPE_MAP.get(raw.lower(), "format")


def _map_momentum(raw: str) -> str:
    return _MOMENTUM_MAP.get(raw.lower(), "rising")


def _hook_to_emotion(hook_type: str) -> str:
    return _HOOK_EMOTION_MAP.get(hook_type, "engagement")
