"""
Instagram Intelligence Router — Connected AI Ecosystem endpoints.

Every endpoint that produces a viral post funnels through the
``EcosystemWriter``, which atomically writes the post into:

    viral_posts          + the AI prompts + visual fingerprint + embeddings
    hook_library         (deduped per user)
    viral_post_personas  (M:N persona match links)

Scraping is delegated to ``IGScraperFacade``, which tries Playwright
first and falls back to instaloader / mock data.

Endpoints
---------
POST /api/instagram/discover-brands   → niche → top brand accounts
POST /api/instagram/scrape-profile    → full profile + posts (PERSISTS)
POST /api/instagram/scrape-post       → single post deep extraction (PERSISTS)
POST /api/instagram/analyze-profile   → content strategy analysis (PERSISTS)
POST /api/instagram/top-viral-posts   → top-N viral posts from a profile (PERSISTS)
POST /api/instagram/visual-analysis   → image URL visual intelligence
POST /api/instagram/similar-posts     → semantic / visual similarity search  (Stage E)
POST /api/instagram/generate-content  → AI content brief from viral patterns (Stage E)
"""
from __future__ import annotations

from typing import Annotated, Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from supabase import AsyncClient

from app.core.logging import get_logger
from app.db.repositories.cache import CacheRepository
from app.dependencies.auth import CurrentUser, get_current_user, get_user_db
from app.services.analysis.content_analyzer import InstagramContentAnalyzer
from app.services.analysis.visual_analyzer import InstagramVisualAnalyzer
from app.services.intelligence.embeddings import get_embeddings_service
from app.services.llm_client import get_llm_client
from app.services.intelligence.ecosystem_writer import EcosystemWriter, post_key
from app.services.scraping.facade import IGScraperFacade

logger = get_logger("instagram_router")
router = APIRouter(prefix="/api/instagram", tags=["instagram"])

_content_analyzer = InstagramContentAnalyzer()
_visual_analyzer  = InstagramVisualAnalyzer()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------


class DiscoverBrandsRequest(BaseModel):
    niche: str = Field(..., min_length=1, max_length=100, description="Fashion niche keyword (e.g. 'hijab', 'sportswear')")
    limit: int = Field(default=10, ge=1, le=30)


class ScrapeProfileRequest(BaseModel):
    username:    str = Field(..., min_length=1, max_length=100)
    post_limit:  int = Field(default=12, ge=1, le=30)
    niche:       Optional[str] = Field(default=None, max_length=100)
    persist:     bool = Field(default=True, description="Persist results into the connected ecosystem")


class ScrapePostRequest(BaseModel):
    url:         str = Field(..., min_length=10, max_length=500, description="Instagram post URL or shortcode")
    niche:       Optional[str] = Field(default=None, max_length=100)
    persist:     bool = Field(default=True)


class AnalyzeProfileRequest(BaseModel):
    username:    str = Field(..., min_length=1, max_length=100)
    post_limit:  int = Field(default=12, ge=1, le=30)
    niche:       Optional[str] = Field(default=None, max_length=100)
    persist:     bool = Field(default=True)


class TopViralPostsRequest(BaseModel):
    username:    str = Field(..., min_length=1, max_length=100)
    post_limit:  int = Field(default=12, ge=1, le=30)
    top_n:       int = Field(default=5,  ge=1, le=20)
    niche:       Optional[str] = Field(default=None, max_length=100)
    persist:     bool = Field(default=True)


class VisualAnalysisRequest(BaseModel):
    image_url:   str = Field(..., min_length=10, max_length=2000)
    niche:       str = Field(default="fashion", max_length=100)
    post_data:   Optional[Dict[str, Any]] = Field(default=None)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _scrape_failure_response(result: Dict[str, Any], target: str) -> None:
    """
    Raise an appropriate HTTPException when the facade returned a failure.

    The facade returns ``source = 'none'`` when all strategies failed; in
    that case we surface 422 with the underlying error.  We no longer raise
    503 since the facade always has at least the mock fallback available.
    """
    if result.get("source") == "none" or not result.get("success", True):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error":  result.get("error", "scrape_failed"),
                "target": target,
                "source": result.get("source", "none"),
            },
        )


async def _build_prompts_for_post(
    post: Dict[str, Any],
    niche: str,
) -> tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Run the visual analyzer on a post's image and return (visual, prompts).
    Both are empty-dict on failure (so the writer just skips those fields).
    """
    image_url = post.get("image_url") or post.get("thumbnail_url")
    if not image_url:
        return {}, {}
    try:
        visual = await _visual_analyzer.analyze_image_url(image_url)
        if not visual.get("success"):
            return {}, {}
        prompts = {
            "image_prompt": _visual_analyzer.generate_image_prompt(
                visual, post_data=post, niche=niche,
            ),
            "caption_prompt": _visual_analyzer.generate_caption_prompt(
                visual, post_data=post, niche=niche,
            ),
            "recreation_brief": _visual_analyzer.generate_recreation_brief(
                visual, post_data=post, niche=niche,
            ),
        }
        return visual, prompts
    except Exception as exc:
        logger.warning("⚠️ visual_prompt_build_failed", error=str(exc), url=image_url[:60])
        return {}, {}


# ---------------------------------------------------------------------------
# POST /api/instagram/discover-brands
# ---------------------------------------------------------------------------


@router.post("/discover-brands")
async def discover_brands(
    body: DiscoverBrandsRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db:   Annotated[AsyncClient, Depends(get_user_db)],
) -> Dict[str, Any]:
    """Discover top Instagram brand accounts in a fashion niche via hashtag exploration."""
    logger.info("🔍 discover_brands_request", niche=body.niche, limit=body.limit, user=user.id)

    cache = CacheRepository(db)
    facade = IGScraperFacade(cache=cache, max_workers=2)
    brands = await facade.discover_niche_brands(body.niche, limit=body.limit)

    logger.info("✅ discover_brands_done", niche=body.niche, found=len(brands))
    return {
        "niche":  body.niche,
        "brands": brands,
        "total":  len(brands),
        "source": (brands[0].get("source") if brands else "none"),
    }


# ---------------------------------------------------------------------------
# POST /api/instagram/scrape-profile
# ---------------------------------------------------------------------------


@router.post("/scrape-profile")
async def scrape_profile(
    body: ScrapeProfileRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db:   Annotated[AsyncClient, Depends(get_user_db)],
) -> Dict[str, Any]:
    """Scrape a complete Instagram profile and (optionally) persist into the ecosystem."""
    logger.info("📍 scrape_profile_request", username=body.username, niche=body.niche, user=user.id)

    cache  = CacheRepository(db)
    facade = IGScraperFacade(cache=cache, max_workers=3)
    profile = await facade.scrape_profile(
        body.username,
        post_limit=body.post_limit,
    )

    _scrape_failure_response(profile, body.username)

    # 🔗 ECOSYSTEM — persist every post in the profile
    persist_summary: Dict[str, Any] = {"persisted": 0, "errors": []}
    if body.persist:
        writer = EcosystemWriter(db)
        posts = profile.get("posts") or []
        # Visual + prompts built per post (best-effort; failures are logged silently)
        prompts_by_key:  Dict[str, Dict[str, Any]] = {}
        visual_by_key:   Dict[str, Dict[str, Any]] = {}
        for p in posts:
            key = post_key(p)
            v, pr = await _build_prompts_for_post(p, niche=body.niche or "fashion")
            if v:
                visual_by_key[key] = v
            if pr:
                prompts_by_key[key] = pr

        summaries = await writer.persist_many(
            user_id=user.id,
            posts=posts,
            niche=body.niche,
            scraper_source=profile.get("source", "playwright"),
            prompts_by_shortcode=prompts_by_key,
            visual_by_shortcode=visual_by_key,
        )
        persist_summary = {
            "persisted":       sum(1 for s in summaries if s["viral_post_id"]),
            "hook_writes":     sum(1 for s in summaries if s["hook_id"]),
            "persona_matches": sum(s["persona_matches"] for s in summaries),
            "errors":          [e for s in summaries for e in s["errors"]][:10],
        }

    logger.info(
        "✅ scrape_profile_done",
        username=body.username,
        posts=len(profile.get("posts") or []),
        followers=profile.get("followers", 0),
        persisted=persist_summary["persisted"],
    )
    return {
        **profile,
        "persistence": persist_summary,
    }


# ---------------------------------------------------------------------------
# POST /api/instagram/scrape-post
# ---------------------------------------------------------------------------


@router.post("/scrape-post")
async def scrape_post(
    body: ScrapePostRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db:   Annotated[AsyncClient, Depends(get_user_db)],
) -> Dict[str, Any]:
    """Scrape a single Instagram post with full content extraction and comment analysis."""
    logger.info("📸 scrape_post_request", url=body.url[:60], user=user.id)

    cache  = CacheRepository(db)
    facade = IGScraperFacade(cache=cache, max_workers=2)
    post   = await facade.scrape_post(body.url)

    _scrape_failure_response(post, body.url)

    # Enrich with content DNA analysis
    analysis = _content_analyzer.analyze_post(post, followers=post.get("followers", 0))
    post["content_dna"] = analysis

    # Visual analysis + prompts
    visual, prompts = await _build_prompts_for_post(post, niche=body.niche or "fashion")
    if visual:
        post["visual_analysis"] = visual
    if prompts:
        post["prompts"] = prompts

    # 🔗 ECOSYSTEM — persist
    persist_summary: Dict[str, Any] = {"persisted": 0}
    if body.persist:
        try:
            writer = EcosystemWriter(db)
            summary = await writer.persist_one(
                user_id=user.id,
                post=post,
                visual_analysis=visual or None,
                prompts=prompts or None,
                niche=body.niche,
                scraper_source=post.get("source", "playwright"),
            )
            persist_summary = {
                "persisted":       1 if summary["viral_post_id"] else 0,
                "viral_post_id":   summary["viral_post_id"],
                "hook_id":         summary["hook_id"],
                "persona_matches": summary["persona_matches"],
            }
        except Exception as exc:
            logger.warning("⚠️ scrape_post_persist_failed", error=str(exc))
            persist_summary["error"] = str(exc)

    logger.info(
        "✅ scrape_post_done",
        shortcode=post.get("shortcode"),
        viral_score=post.get("viral_score"),
        persisted=persist_summary.get("persisted"),
    )
    return {
        **post,
        "persistence": persist_summary,
    }


# ---------------------------------------------------------------------------
# POST /api/instagram/analyze-profile
# ---------------------------------------------------------------------------


@router.post("/analyze-profile")
async def analyze_profile(
    body: AnalyzeProfileRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db:   Annotated[AsyncClient, Depends(get_user_db)],
) -> Dict[str, Any]:
    """
    Scrape a profile and run full content strategy analysis:
    hook patterns, tone breakdown, psychological triggers, and strategy blueprint.
    """
    logger.info("🧬 analyze_profile_request", username=body.username, user=user.id)

    cache   = CacheRepository(db)
    facade  = IGScraperFacade(cache=cache, max_workers=3)
    profile = await facade.scrape_profile(body.username, post_limit=body.post_limit)

    _scrape_failure_response(profile, body.username)

    posts     = profile.get("posts", [])
    followers = profile.get("followers", 0)

    strategy = _content_analyzer.analyze_brand_content_strategy(posts, followers=followers)

    # 🔗 ECOSYSTEM — persist
    persist_summary: Dict[str, Any] = {"persisted": 0}
    if body.persist:
        try:
            writer = EcosystemWriter(db)
            prompts_by_key:  Dict[str, Dict[str, Any]] = {}
            visual_by_key:   Dict[str, Dict[str, Any]] = {}
            for p in posts:
                key = post_key(p)
                v, pr = await _build_prompts_for_post(p, niche=body.niche or "fashion")
                if v:
                    visual_by_key[key] = v
                if pr:
                    prompts_by_key[key] = pr

            summaries = await writer.persist_many(
                user_id=user.id,
                posts=posts,
                niche=body.niche,
                scraper_source=profile.get("source", "playwright"),
                prompts_by_shortcode=prompts_by_key,
                visual_by_shortcode=visual_by_key,
            )
            persist_summary = {
                "persisted":       sum(1 for s in summaries if s["viral_post_id"]),
                "hook_writes":     sum(1 for s in summaries if s["hook_id"]),
                "persona_matches": sum(s["persona_matches"] for s in summaries),
            }
        except Exception as exc:
            logger.warning("⚠️ analyze_profile_persist_failed", error=str(exc))
            persist_summary["error"] = str(exc)

    logger.info(
        "✅ analyze_profile_done",
        username=body.username,
        posts_analyzed=len(posts),
        persisted=persist_summary.get("persisted"),
    )

    return {
        "username": body.username,
        "profile": {
            "full_name":   profile.get("full_name"),
            "biography":   profile.get("biography"),
            "followers":   followers,
            "following":   profile.get("following"),
            "post_count":  profile.get("post_count"),
            "is_verified": profile.get("is_verified"),
            "is_business": profile.get("is_business"),
        },
        "content_strategy": strategy,
        "posts_analyzed":   len(posts),
        "persistence":      persist_summary,
    }


# ---------------------------------------------------------------------------
# POST /api/instagram/top-viral-posts
# ---------------------------------------------------------------------------


@router.post("/top-viral-posts")
async def top_viral_posts(
    body: TopViralPostsRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db:   Annotated[AsyncClient, Depends(get_user_db)],
) -> Dict[str, Any]:
    """Return the top-N highest viral-score posts from a profile and persist them."""
    logger.info("🔥 top_viral_posts_request", username=body.username, top_n=body.top_n, user=user.id)

    cache   = CacheRepository(db)
    facade  = IGScraperFacade(cache=cache, max_workers=3)
    profile = await facade.scrape_profile(body.username, post_limit=body.post_limit)

    _scrape_failure_response(profile, body.username)

    posts     = profile.get("posts", [])
    followers = profile.get("followers", 0)

    # Enrich with content DNA + sort
    enriched: List[Dict[str, Any]] = []
    for p in posts:
        dna = _content_analyzer.analyze_post(p, followers=followers)
        enriched.append({**p, "content_dna": dna})
    enriched.sort(key=lambda x: x.get("viral_score", 0), reverse=True)
    top = enriched[: body.top_n]

    # 🔗 ECOSYSTEM — only persist the TOP-N (this is the "save top 10 best posts" path)
    persist_summary: Dict[str, Any] = {"persisted": 0}
    if body.persist and top:
        try:
            writer = EcosystemWriter(db)
            prompts_by_key:  Dict[str, Dict[str, Any]] = {}
            visual_by_key:   Dict[str, Dict[str, Any]] = {}
            for p in top:
                key = post_key(p)
                v, pr = await _build_prompts_for_post(p, niche=body.niche or "fashion")
                if v:
                    visual_by_key[key] = v
                if pr:
                    prompts_by_key[key] = pr

            summaries = await writer.persist_many(
                user_id=user.id,
                posts=top,
                niche=body.niche,
                scraper_source=profile.get("source", "playwright"),
                prompts_by_shortcode=prompts_by_key,
                visual_by_shortcode=visual_by_key,
            )
            persist_summary = {
                "persisted":       sum(1 for s in summaries if s["viral_post_id"]),
                "hook_writes":     sum(1 for s in summaries if s["hook_id"]),
                "persona_matches": sum(s["persona_matches"] for s in summaries),
            }
        except Exception as exc:
            logger.warning("⚠️ top_viral_persist_failed", error=str(exc))
            persist_summary["error"] = str(exc)

    logger.info(
        "✅ top_viral_posts_done",
        username=body.username,
        top_n=len(top),
        persisted=persist_summary.get("persisted"),
    )

    return {
        "username":        body.username,
        "followers":       followers,
        "top_viral_posts": top,
        "total_analyzed":  len(posts),
        "persistence":     persist_summary,
    }


# ---------------------------------------------------------------------------
# POST /api/instagram/visual-analysis
# ---------------------------------------------------------------------------


@router.post("/visual-analysis")
async def visual_analysis(
    body: VisualAnalysisRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> Dict[str, Any]:
    """
    Analyze an Instagram image URL for visual style, dominant colors,
    composition, lighting, and generate Midjourney/DALL-E recreation prompts.
    """
    logger.info("🖼️ visual_analysis_request", url=body.image_url[:60], niche=body.niche, user=user.id)

    analysis = await _visual_analyzer.analyze_image_url(body.image_url)

    image_prompt = _visual_analyzer.generate_image_prompt(
        analysis,
        post_data=body.post_data,
        niche=body.niche,
    )
    caption_prompt = _visual_analyzer.generate_caption_prompt(
        analysis,
        post_data=body.post_data,
        niche=body.niche,
    )
    recreation_brief = _visual_analyzer.generate_recreation_brief(
        analysis,
        post_data=body.post_data,
        niche=body.niche,
    )

    logger.info(
        "✅ visual_analysis_done",
        visual_style=analysis.get("visual_style"),
        aesthetic=analysis.get("aesthetic_category"),
        success=analysis.get("success"),
    )

    return {
        "image_url": body.image_url,
        "niche":     body.niche,
        "analysis":  analysis,
        "prompts": {
            "image_prompt":     image_prompt,
            "caption_prompt":   caption_prompt,
            "recreation_brief": recreation_brief,
        },
    }


# ---------------------------------------------------------------------------
# Stage E — additional intelligence endpoints
# ---------------------------------------------------------------------------


class SimilarPostsRequest(BaseModel):
    """Either ``query_text`` OR ``viral_post_id`` must be set."""
    query_text:    Optional[str]  = Field(default=None, max_length=2000)
    viral_post_id: Optional[str]  = Field(default=None)
    mode:          str            = Field(default="caption", description="'caption' | 'visual'")
    limit:         int            = Field(default=10, ge=1, le=30)
    threshold:     float          = Field(default=0.55, ge=0.0, le=1.0)


class GenerateContentRequest(BaseModel):
    niche:         str            = Field(..., min_length=1, max_length=100)
    intent:        str            = Field(
        default="post",
        description="'post' | 'reel' | 'carousel' | 'story'",
    )
    persona_id:    Optional[str]  = Field(default=None)
    hook_type:     Optional[str]  = Field(default=None, max_length=40)
    inspiration_top_n: int        = Field(default=5, ge=1, le=12)


@router.post("/similar-posts")
async def similar_posts(
    body: SimilarPostsRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db:   Annotated[AsyncClient, Depends(get_user_db)],
) -> Dict[str, Any]:
    """
    Find semantically (or visually) similar viral posts in the user's library.

    Two modes:
      - ``mode="caption"`` → embeds ``query_text`` (or the source post's caption)
        and runs ``match_viral_posts_by_caption`` RPC.
      - ``mode="visual"``  → uses the source post's visual fingerprint and runs
        ``match_viral_posts_by_visual``.

    Returns the matches ordered by cosine similarity, with score and the post's
    image_url / caption preview so the UI can render thumbnails immediately.
    """
    if not body.query_text and not body.viral_post_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either query_text or viral_post_id",
        )

    embeddings = get_embeddings_service()
    if not embeddings.available:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Embeddings provider not configured (set GEMINI_API_KEY).",
        )

    # ── Resolve query text ────────────────────────────────────────────────
    query_text: Optional[str] = body.query_text
    if not query_text and body.viral_post_id:
        # Pull the source post's caption (or fingerprint, for visual mode)
        src = await (
            db.table("viral_posts")
            .select("id,caption,visual_style,aesthetic_category,color_palette_name,"
                    "lighting_style,composition_style,psychological_triggers")
            .eq("id", body.viral_post_id)
            .single()
            .execute()
        )
        row = src.data or {}
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"viral_post_id {body.viral_post_id} not found")
        if body.mode == "visual":
            # Reconstruct the fingerprint text from the row's structured fields
            parts: List[str] = []
            for k in ("visual_style", "aesthetic_category", "lighting_style",
                      "composition_style", "color_palette_name"):
                if row.get(k):
                    parts.append(f"{k.replace('_',' ')}: {row[k]}")
            triggers = row.get("psychological_triggers") or []
            if triggers:
                parts.append("triggers: " + ", ".join(triggers))
            query_text = ". ".join(parts) or row.get("caption", "")
        else:
            query_text = row.get("caption", "")

    if not query_text:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail="Empty query text after resolution")

    # ── Generate the query embedding ──────────────────────────────────────
    if body.mode == "visual":
        vec = await embeddings.embed_visual_fingerprint(query_text)
        rpc_name = "match_viral_posts_by_visual"
    else:
        vec = await embeddings.embed_caption(query_text)
        rpc_name = "match_viral_posts_by_caption"

    # ── Run the similarity RPC (defined in v3_ecosystem.sql) ──────────────
    try:
        rpc = await (
            db.rpc(
                rpc_name,
                {
                    "query_embedding": vec,
                    "target_user_id":  user.id,
                    "match_count":     body.limit,
                    "match_threshold": body.threshold,
                },
            )
            .execute()
        )
        matches = rpc.data or []
    except Exception as exc:
        logger.warning("⚠️ similar_posts_rpc_failed", error=str(exc), rpc=rpc_name)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Similarity search failed: {exc}",
        )

    logger.info("✅ similar_posts_done", mode=body.mode, matches=len(matches))
    return {
        "mode":       body.mode,
        "query":      query_text[:300],
        "rpc":        rpc_name,
        "matches":    matches,
        "total":      len(matches),
        "threshold":  body.threshold,
    }


@router.post("/generate-content")
async def generate_content(
    body: GenerateContentRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db:   Annotated[AsyncClient, Depends(get_user_db)],
) -> Dict[str, Any]:
    """
    Synthesize a new content brief drawn from the user's top-performing
    viral posts in a niche.

    Pipeline:
      1. Pick the top-N viral posts in the niche (filtered by hook_type and
         persona_id when provided).
      2. Build a structured prompt that includes their hooks, captions, and
         visual styles as inspiration patterns.
      3. Send to the LLM (Gemini in dev / Anthropic in prod) and return the
         generated brief.
    """
    llm = get_llm_client()
    if not llm.available:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LLM provider not configured (set GEMINI_API_KEY or ANTHROPIC_API_KEY).",
        )

    # ── 1. Inspiration query ─────────────────────────────────────────────
    query = (
        db.table("viral_posts")
        .select("id,username,caption,hook_type,hook_text,visual_style,"
                "aesthetic_category,psychological_triggers,viral_score,image_url")
        .eq("user_id", user.id)
        .eq("niche", body.niche)
        .order("viral_score", desc=True)
        .limit(body.inspiration_top_n)
    )
    if body.hook_type:
        query = query.eq("hook_type", body.hook_type)

    inspiration_resp = await query.execute()
    inspiration = inspiration_resp.data or []

    if not inspiration:
        return {
            "niche": body.niche,
            "intent": body.intent,
            "inspiration_count": 0,
            "generated_brief": "",
            "warning": "No viral posts in this niche yet — scrape some profiles first.",
        }

    # ── 2. Persona context (optional) ────────────────────────────────────
    persona_summary = ""
    if body.persona_id:
        try:
            p_resp = await (
                db.table("audience_personas")
                .select("persona_name,archetype,desires,pain_points,preferred_hook_types,"
                        "preferred_visual_style,psychological_drivers")
                .eq("id", body.persona_id)
                .single()
                .execute()
            )
            p = p_resp.data or {}
            if p:
                persona_summary = (
                    f"\nTarget persona: {p.get('persona_name')} ({p.get('archetype', 'n/a')}).\n"
                    f"  Desires:           {', '.join(p.get('desires') or [])}\n"
                    f"  Pain points:       {', '.join(p.get('pain_points') or [])}\n"
                    f"  Psych drivers:     {', '.join(p.get('psychological_drivers') or [])}\n"
                    f"  Preferred visuals: {p.get('preferred_visual_style', 'n/a')}\n"
                )
        except Exception as exc:
            logger.warning("⚠️ generate_content_persona_lookup_failed", error=str(exc))

    # ── 3. Build the inspiration block ───────────────────────────────────
    inspiration_block = "\n".join(
        f"  [{i+1}] @{p['username']}  (viral_score={p.get('viral_score', 0):.1f}, "
        f"hook={p.get('hook_type', '?')})\n"
        f"      hook: {(p.get('hook_text') or '')[:140]}\n"
        f"      visual: {p.get('visual_style', '?')} / {p.get('aesthetic_category', '?')}\n"
        f"      psych: {', '.join(p.get('psychological_triggers') or [])}\n"
        for i, p in enumerate(inspiration)
    )

    system_prompt = (
        "You are a senior Instagram content strategist for Egyptian fashion and "
        "lifestyle brands.  Your job is to synthesize a NEW content brief — not "
        "copy any single inspiration post — that captures the patterns common "
        "across the user's top-performing references."
    )
    user_prompt = (
        f"NICHE:   {body.niche}\n"
        f"INTENT:  {body.intent}   (post | reel | carousel | story)\n"
        f"HOOK:    {body.hook_type or 'pick whichever fits best'}\n"
        f"{persona_summary}\n"
        f"INSPIRATION (top {len(inspiration)} viral posts in this niche):\n"
        f"{inspiration_block}\n"
        f"Return a content brief in this exact structure:\n"
        f"  HOOK (1 line, in Egyptian Arabic if appropriate)\n"
        f"  CAPTION (3-5 lines)\n"
        f"  VISUAL DIRECTION (1 paragraph — lighting, composition, palette)\n"
        f"  HASHTAGS (5-8 hashtags, mixed Arabic/English where it fits)\n"
        f"  CTA (1 line)\n"
        f"Do NOT mention the inspiration posts directly.  Be original."
    )

    try:
        brief = await llm.complete(
            user_prompt,
            tier="quality",
            max_tokens=900,
            system=system_prompt,
        )
    except Exception as exc:
        logger.error("❌ generate_content_llm_failed", error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LLM call failed: {exc}",
        )

    logger.info(
        "✅ generate_content_done",
        niche=body.niche,
        intent=body.intent,
        inspiration=len(inspiration),
    )
    return {
        "niche":              body.niche,
        "intent":             body.intent,
        "hook_type":          body.hook_type,
        "persona_id":         body.persona_id,
        "inspiration_count":  len(inspiration),
        "inspiration_ids":    [p["id"] for p in inspiration],
        "generated_brief":    brief,
        "provider":           llm.provider,
    }
