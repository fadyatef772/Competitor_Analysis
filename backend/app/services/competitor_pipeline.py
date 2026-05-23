"""
Competitor analysis pipeline.

Takes any public Instagram username, scrapes the profile, runs viral/DNA/
engagement/sentiment analysis, generates AI insights, and persists everything
to:
  - competitor_analyses  (full analysis blob)
  - viral_posts          (per-post viral intelligence)
  - hook_library         (extracted reusable hooks)
  - trend_alerts         (market signals detected)
  - audience_personas    (LLM-synthesised audience archetype)

Scraping is delegated to ``IGScraperFacade`` (Playwright → instaloader → mock)
so this pipeline benefits from the same multi-strategy reliability as the
``/api/instagram/*`` router.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.repositories.cache import CacheRepository
from app.db.repositories.competitor import CompetitorRepository
from app.db.repositories.hooks import HooksRepository
from app.db.repositories.personas import PersonasRepository
from app.db.repositories.trends import TrendsRepository
from app.db.repositories.viral_posts import ViralPostsRepository
from app.db.supabase_client import get_service_client
from app.services.analysis.content_dna import ContentDNAAnalyzer, analyze_post_dna
from app.services.analysis.engagement import EngagementAnalyzer
from app.services.analysis.hook_extractor import HookExtractor, classify_hook, extract_hook_text, build_hook_framework
from app.services.analysis.sentiment import SentimentAnalyzer
from app.services.analysis.viral_detector import ViralDetector
from app.services.analysis.viral_scorer import ViralScorer
from app.services.insights.generator import InsightsGenerator
from app.services.intelligence.persona_extractor import PersonaExtractor
from app.services.intelligence.reverse_engineer import ReverseEngineer
from app.services.intelligence.trend_detector import TrendDetector
from app.services.scraping.facade import IGScraperFacade

logger = get_logger("competitor_pipeline")


async def run_competitor_analysis(analysis_id: str, username: str, user_id: str) -> None:
    client = await get_service_client()
    repo = CompetitorRepository(client)
    cache_repo = CacheRepository(client)
    settings = get_settings()

    try:
        await repo.update_status(analysis_id, status="scraping")

        facade = IGScraperFacade(cache=cache_repo, max_workers=3)
        profile = await facade.scrape_profile(
            username,
            post_limit=settings.brand_posts_limit,
            include_comments=True,
        )

        if not profile or not profile.get("success"):
            await repo.update_status(
                analysis_id, status="failed",
                error_message=f"Could not fetch profile for @{username} (source={profile.get('source','none') if profile else 'none'})",
            )
            return

        await repo.update_status(analysis_id, status="analyzing")

        posts = profile.get("posts") or []
        followers = profile.get("followers") or 0

        # ── Analysis engines ───────────────────────────────────────────────
        engagement_analyzer = EngagementAnalyzer()
        sentiment_analyzer = SentimentAnalyzer()
        viral_detector = ViralDetector()
        viral_scorer = ViralScorer()
        content_dna_analyzer = ContentDNAAnalyzer()
        hook_extractor = HookExtractor()
        insights_gen = InsightsGenerator()
        re_engine = ReverseEngineer()
        persona_extractor = PersonaExtractor()
        trend_detector = TrendDetector()

        engagement = engagement_analyzer.analyze_brand(profile, posts)
        sentiment = sentiment_analyzer.analyze_brand_comments(posts)
        viral_data = viral_detector.detect(posts, followers)
        content_dna = content_dna_analyzer.analyze(posts)
        v2_scores = viral_scorer.score_brand(profile, posts)
        top_patterns = content_dna_analyzer.top_patterns(posts)
        trends = trend_detector.detect_trends(posts, followers)

        brand_ctx = {
            "username": username,
            "score": viral_data["viral_score"],
            "biography": profile.get("biography", ""),
            "sample_captions": profile.get("sample_captions", []),
        }
        insight = await insights_gen.generate(brand_ctx, engagement, sentiment)

        top_hashtags = content_dna.pop("top_hashtags", [])

        sorted_posts = sorted(
            posts,
            key=lambda p: (p.get("likes", 0) or 0) + (p.get("comments_count", 0) or 0),
            reverse=True,
        )
        top_hook_analysis = hook_extractor.top_hooks_by_type(sorted_posts[:20])

        brand_blueprint = await re_engine.reverse_engineer_brand(
            brand={"username": username, "followers": followers},
            posts=sorted_posts,
            top_n=3,
        )

        all_comments = []
        for p in posts:
            for c in (p.get("comments") or []):
                all_comments.append({"text": c.get("text") or ""})
        persona_data = await persona_extractor.extract_persona(
            brand={"username": username, "followers": followers},
            comments=all_comments,
        )

        # ── Build main competitor_analyses result blob ─────────────────────
        result = {
            "full_name": profile.get("full_name"),
            "biography": profile.get("biography", ""),
            "followers": followers,
            "following": profile.get("following", 0),
            "post_count": profile.get("post_count", 0),
            "profile_pic_url": profile.get("profile_pic_url"),
            "is_private": profile.get("is_private", False),
            "is_business": profile.get("is_business", False),
            "viral_score": viral_data["viral_score"],
            "engagement_score": viral_data["engagement_score"],
            "avg_engagement_rate": engagement.get("avg_engagement_rate", 0),
            "avg_likes": engagement.get("avg_likes_per_post", 0),
            "avg_comments": engagement.get("avg_comments_per_post", 0),
            "posting_frequency_days": engagement.get("posting_frequency_days"),
            "best_posting_day": engagement.get("best_posting_day"),
            "best_posting_hour": engagement.get("best_posting_hour"),
            "top_hashtags": top_hashtags,
            "viral_posts": viral_data["viral_posts"],
            "content_dna": {
                **content_dna,
                "viral_patterns": viral_data.get("viral_patterns", {}),
                "sentiment": sentiment,
                "hook_distribution": top_patterns.get("hook_distribution", {}),
                "dominant_hook": top_patterns.get("dominant_hook_type"),
                "top_emotions": top_patterns.get("top_emotions", []),
                "dominant_cta": top_patterns.get("dominant_cta"),
            },
            "ai_insights": {
                **insight,
                "engagement_benchmark": {
                    "avg_er": viral_data["avg_engagement_rate"],
                    "viral_score": viral_data["viral_score"],
                    "engagement_score": viral_data["engagement_score"],
                },
                "v2_scores": v2_scores,
                "brand_blueprint": brand_blueprint.get("brand_blueprint"),
                "dominant_hook": brand_blueprint.get("dominant_hook"),
                "reverse_engineering": brand_blueprint.get("analyses", [])[:2],
                "audience_persona": persona_data,
                "trend_signals": trends[:3],
                "hook_library": top_hook_analysis,
            },
            "scraped_at": datetime.now(timezone.utc).isoformat(),
        }

        await repo.save_results(analysis_id, result)
        logger.info("competitor_analysis_completed", username=username, viral_score=result["viral_score"])

        # ── Fan-out: persist intelligence to dedicated v2 tables ───────────
        await _persist_viral_posts(
            client=client,
            user_id=user_id,
            username=username,
            posts=sorted_posts,
            followers=followers,
            viral_scorer=viral_scorer,
            re_engine=re_engine,
            brand_blueprint=brand_blueprint,
        )
        await _persist_hooks(
            client=client,
            user_id=user_id,
            username=username,
            top_hook_analysis=top_hook_analysis,
            followers=followers,
        )
        await _persist_trends(
            client=client,
            user_id=user_id,
            trends=trends,
        )
        await _persist_persona(
            client=client,
            user_id=user_id,
            analysis_id=analysis_id,
            persona_data=persona_data,
        )

    except Exception as e:
        logger.error("competitor_analysis_failed", analysis_id=analysis_id, error=str(e), exc_info=True)
        try:
            await repo.update_status(
                analysis_id, status="failed", error_message=str(e)[:500]
            )
        except Exception:
            pass


# ── v2 persistence helpers ─────────────────────────────────────────────────

async def _persist_viral_posts(
    *,
    client,
    user_id: str,
    username: str,
    posts: List[Dict[str, Any]],
    followers: int,
    viral_scorer: ViralScorer,
    re_engine: ReverseEngineer,
    brand_blueprint: Dict[str, Any],
) -> None:
    """Save top-scoring posts to viral_posts table."""
    if not posts:
        return

    # Build per-post reverse engineering map from brand_blueprint
    re_map: Dict[str, Dict] = {}
    for item in brand_blueprint.get("analyses", []):
        pid = item.get("post_id")
        if pid:
            re_map[pid] = item.get("analysis", {})

    rows = []
    for post in posts[:30]:  # persist top 30
        scores = viral_scorer.score_post(post, followers)
        if scores["viral_score"] < 5:  # skip noise
            continue

        dna = analyze_post_dna(post)
        cap_dna = dna.get("caption_dna", {})
        post_id = post.get("post_id", "")
        re_analysis = re_map.get(post_id, {})

        row: Dict[str, Any] = {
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
            "hook_text": cap_dna.get("hook_text", "")[:500],
            "emotional_triggers": cap_dna.get("emotions", []),
            "caption_dna": cap_dna,
            "hashtag_dna": dna.get("hashtag_dna", []),
            "design_dna": dna.get("design_dna", {}),
            "why_it_worked": re_analysis.get("why_it_worked"),
            "reverse_engineered": re_analysis,
            "cta_type": cap_dna.get("cta_type"),
            "category": "fashion",
        }
        rows.append(row)

    if rows:
        repo = ViralPostsRepository(client)
        try:
            await repo.upsert_many(rows)
            logger.info("viral_posts_saved", count=len(rows), username=username)
        except Exception as e:
            logger.warning("viral_posts_save_failed", error=str(e), username=username)


async def _persist_hooks(
    *,
    client,
    user_id: str,
    username: str,
    top_hook_analysis: Dict[str, List],
    followers: int,
) -> None:
    """Flatten and save hook library entries."""
    rows = []
    for hook_type, hook_list in top_hook_analysis.items():
        for entry in hook_list[:5]:  # max 5 per type per run
            hook_text = (entry.get("hook_text") or "").strip()
            if not hook_text or len(hook_text) < 5:
                continue

            likes = entry.get("likes", 0) or 0
            comments = entry.get("comments_count", 0) or 0
            er = ((likes + comments) / max(followers, 1)) * 100
            virality = min(100.0, (er / 2.5) * 50)

            dedup_key = hook_text[:200]
            row: Dict[str, Any] = {
                "user_id": user_id,
                "username": username,
                "hook_type": hook_type,
                "hook_text": hook_text,
                "hook_framework": entry.get("hook_framework") or build_hook_framework(hook_type, hook_text),
                "emotional_intent": _hook_to_emotion(hook_type),
                "niche": "fashion",
                "avg_engagement_rate": round(er, 4),
                "virality_signal": round(virality, 2),
                "dedup_key": dedup_key,
            }
            rows.append(row)

    if rows:
        repo = HooksRepository(client)
        try:
            await repo.upsert_many(rows)
            logger.info("hooks_saved", count=len(rows), username=username)
        except Exception as e:
            logger.warning("hooks_save_failed", error=str(e), username=username)


async def _persist_trends(
    *,
    client,
    user_id: str,
    trends: List[Dict[str, Any]],
) -> None:
    """Save detected trends, skipping duplicates within 24h."""
    if not trends:
        return

    repo = TrendsRepository(client)
    rows = []
    for t in trends[:10]:
        title = t.get("title", "").strip()
        if not title:
            continue
        rows.append({
            "user_id": user_id,
            "category": "fashion",
            "trend_type": _map_trend_type(t.get("trend_type", "format")),
            "title": title,
            "description": t.get("description") or t.get("reason", ""),
            "evidence": t.get("evidence", []),
            "velocity_score": float(t.get("velocity_score", 0) or 0),
            "momentum": _map_momentum(t.get("momentum", "rising")),
            "pct_change_7d": float(t.get("pct_change_7d", 0) or 0),
            "detected_at": datetime.now(timezone.utc).isoformat(),
        })

    if rows:
        try:
            await repo.insert_deduped(rows)
            logger.info("trends_saved", count=len(rows))
        except Exception as e:
            logger.warning("trends_save_failed", error=str(e))


async def _persist_persona(
    *,
    client,
    user_id: str,
    analysis_id: str,
    persona_data: Dict[str, Any],
) -> None:
    """Save extracted persona to audience_personas table."""
    if not persona_data or not persona_data.get("persona_name"):
        return

    row: Dict[str, Any] = {
        "user_id": user_id,
        "competitor_id": analysis_id,
        "persona_name": persona_data.get("persona_name", "Unknown Persona"),
        "age_range": persona_data.get("age_range"),
        "gender": persona_data.get("gender"),
        "archetype": persona_data.get("archetype"),
        "motivations": persona_data.get("motivations", []),
        "pain_points": persona_data.get("pain_points", []),
        "desires": persona_data.get("desires", []),
        "objections": persona_data.get("objections", []),
        "language_patterns": persona_data.get("language_patterns", []),
        "buying_triggers": persona_data.get("buying_triggers", []),
        "dominant_sentiment": persona_data.get("dominant_sentiment"),
        "comment_sample_count": int(persona_data.get("comment_sample_count", 0) or 0),
        "confidence_score": float(persona_data.get("confidence_score", 0) or 0),
        "marketing_message": persona_data.get("marketing_message", ""),
    }

    repo = PersonasRepository(client)
    try:
        await repo.upsert_for_competitor(analysis_id, row)
        logger.info("persona_saved", competitor_id=analysis_id)
    except Exception as e:
        logger.warning("persona_save_failed", error=str(e))


# ── Mapping helpers ────────────────────────────────────────────────────────

_TREND_TYPE_MAP = {
    "hook": "hook",
    "format": "format",
    "hashtag": "hashtag",
    "design": "design",
    "creator": "creator",
    "niche": "niche",
    "audience": "audience",
    "video": "format",
    "cultural": "niche",
}

_MOMENTUM_MAP = {
    "rising": "rising",
    "peak": "peak",
    "declining": "declining",
    "new": "new",
    "accelerating": "rising",
    "stable": "rising",
}

_HOOK_EMOTION_MAP = {
    "curiosity": "intrigue",
    "emotional": "resonance",
    "social_proof": "trust",
    "storytelling": "empathy",
    "urgency": "fomo",
    "exclusivity": "status",
    "transformation": "hope",
    "question": "engagement",
    "controversy": "shock",
    "direct": "clarity",
}


def _map_trend_type(raw: str) -> str:
    return _TREND_TYPE_MAP.get(raw.lower(), "format")


def _map_momentum(raw: str) -> str:
    return _MOMENTUM_MAP.get(raw.lower(), "rising")


def _hook_to_emotion(hook_type: str) -> str:
    return _HOOK_EMOTION_MAP.get(hook_type, "engagement")
