"""
Unified Instagram Scraper Facade.

Single entry point that orchestrates all three scraping strategies in a
deterministic preference order, returning the FIRST successful result:

    1. Playwright (production)   — full browser automation, richest data,
                                   bypasses login walls when authenticated.
    2. Instaloader (fallback)    — graphql client, faster, no browser, but
                                   subject to Instagram rate limits.
    3. Mock data (last resort)   — guarantees the pipeline never crashes
                                   during development without IG creds.

All callers in the codebase (competitor_pipeline, niche scan, instagram
router) should depend on this facade rather than on individual scraper
classes — that keeps the data shape consistent across pipelines and lets us
swap scrapers without touching downstream analysis code.

Public surface
--------------
``IGScraperFacade.scrape_profile(username, post_limit) -> dict``
``IGScraperFacade.scrape_post(url_or_shortcode)        -> dict``
``IGScraperFacade.discover_niche_brands(niche, limit)  -> list[dict]``

Each returns a dict with a ``success`` boolean, a ``source`` string
indicating which strategy succeeded ("playwright" | "instaloader" |
"mock"), and the canonical post/profile/brand schema.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.db.repositories.cache import CacheRepository
from app.services.scraping.instagram_scraper import InstagramScraper
from app.services.scraping.playwright_scraper import (
    PlaywrightInstagramScraper,
    _PLAYWRIGHT_AVAILABLE,
)

logger = get_logger("scraper_facade")


# ---------------------------------------------------------------------------
# Canonical shape converters — coerce instaloader's older data shape into
# the same dict structure as the Playwright scraper produces.
# ---------------------------------------------------------------------------

def _instaloader_profile_to_canonical(profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Translate instaloader's profile dict to the Playwright canonical shape."""
    if not profile:
        return {"success": False, "error": "instaloader_returned_none"}

    canonical_posts: List[Dict[str, Any]] = []
    for p in profile.get("posts") or []:
        canonical_posts.append({
            "post_id":        p.get("post_id", ""),
            "shortcode":      p.get("post_id", ""),
            "url":            f"https://www.instagram.com/p/{p.get('post_id', '')}/",
            "caption":        p.get("caption", "") or "",
            "image_url":      p.get("image_url"),
            "thumbnail_url":  p.get("image_url"),
            "video_url":      None,
            "is_video":       p.get("is_video", False),
            "content_type":   "video" if p.get("is_video") else "image",
            "likes":          int(p.get("likes", 0) or 0),
            "comments_count": int(p.get("comments_count", 0) or 0),
            "views":          0,
            "posted_at":      p.get("timestamp"),
            "username":       p.get("username") or profile.get("username", ""),
            "location":       p.get("location"),
            "comments":       p.get("comments", []),
        })

    return {
        "username":        profile.get("username", ""),
        "full_name":       profile.get("full_name", ""),
        "biography":       profile.get("biography", ""),
        "followers":       int(profile.get("followers", 0) or 0),
        "following":       int(profile.get("following", 0) or 0),
        "post_count":      int(profile.get("post_count", 0) or 0),
        "profile_pic_url": profile.get("profile_pic_url"),
        "is_private":      bool(profile.get("is_private", False)),
        "is_business":     bool(profile.get("is_business", False)),
        "is_verified":     False,
        "external_url":    None,
        "posts":           canonical_posts,
        "sample_captions": profile.get("sample_captions", []),
        "scraped_at":      profile.get("scraped_at"),
        "success":         True,
    }


# ---------------------------------------------------------------------------
# Facade
# ---------------------------------------------------------------------------

class IGScraperFacade:
    """
    Unified scraper that tries strategies in order and returns the first
    successful result, tagging the response with the strategy that won.

    Usage::

        facade = IGScraperFacade(cache=cache_repo)
        profile = await facade.scrape_profile("nike", post_limit=12)
        if profile["success"]:
            ...

    The facade is cheap to construct — it does NOT launch a browser at
    init.  Browsers are launched lazily inside the strategies and torn
    down after the call completes.
    """

    def __init__(
        self,
        *,
        cache: Optional[CacheRepository] = None,
        max_workers: int = 3,
    ):
        self.cache = cache
        self.max_workers = max_workers

    # ── Profile ───────────────────────────────────────────────────────────

    async def scrape_profile(
        self,
        username: str,
        *,
        post_limit: int = 12,
        include_comments: bool = True,
    ) -> Dict[str, Any]:
        """Scrape a profile, returning the canonical shape."""
        logger.info("🔀 facade_scrape_profile_start", username=username, post_limit=post_limit)

        # Strategy 1 — Playwright (preferred when available)
        if _PLAYWRIGHT_AVAILABLE:
            try:
                from app.services.scraping.browser_pool import browser_pool
                pool = browser_pool if browser_pool.is_ready else None
                async with PlaywrightInstagramScraper(
                    max_workers=self.max_workers,
                    pool=pool,
                ) as scraper:
                    result = await scraper.scrape_instagram_profile(
                        username=username,
                        post_limit=post_limit,
                    )
                if result.get("success") and result.get("posts"):
                    result["source"] = "playwright"
                    logger.info(
                        "✅ facade_profile_via_playwright",
                        username=username,
                        posts=len(result.get("posts") or []),
                        pooled=pool is not None,
                    )
                    return result
                logger.warning(
                    "↪︎ facade_playwright_returned_empty",
                    username=username,
                    error=result.get("error"),
                )
            except Exception as exc:
                logger.warning("⚠️ facade_playwright_threw", username=username, error=str(exc))

        # Strategy 2 — Instaloader fallback
        try:
            instaloader_scraper = InstagramScraper(cache=self.cache)
            il_result = await instaloader_scraper.scrape_profile(
                username,
                post_limit=post_limit,
                include_comments=include_comments,
            )
            canonical = _instaloader_profile_to_canonical(il_result)
            if canonical.get("success"):
                canonical["source"] = "instaloader"
                logger.info(
                    "✅ facade_profile_via_instaloader",
                    username=username,
                    posts=len(canonical.get("posts") or []),
                )
                return canonical
        except Exception as exc:
            logger.warning("⚠️ facade_instaloader_threw", username=username, error=str(exc))

        # Strategy 3 — Mock data (development safety net)
        try:
            from app.services.scraping.mock_data import get_mock_profile
            mock = get_mock_profile(username)
            canonical = _instaloader_profile_to_canonical(mock)
            canonical["source"] = "mock"
            logger.info("⚠️ facade_profile_via_mock", username=username)
            return canonical
        except Exception as exc:
            logger.error("❌ facade_profile_all_strategies_failed", username=username, error=str(exc))
            return {
                "success": False,
                "username": username,
                "error":    f"all_scraping_strategies_failed: {exc}",
                "source":   "none",
                "posts":    [],
            }

    # ── Single post ────────────────────────────────────────────────────────

    async def scrape_post(self, url_or_shortcode: str) -> Dict[str, Any]:
        """Scrape a single post by URL or shortcode."""
        logger.info("🔀 facade_scrape_post_start", target=url_or_shortcode[:80])

        # Strategy 1 — Playwright
        if _PLAYWRIGHT_AVAILABLE:
            try:
                from app.services.scraping.browser_pool import browser_pool
                pool = browser_pool if browser_pool.is_ready else None
                async with PlaywrightInstagramScraper(
                    max_workers=self.max_workers,
                    pool=pool,
                ) as scraper:
                    result = await scraper.scrape_single_instagram_post(url_or_shortcode)
                if result.get("success"):
                    result["source"] = "playwright"
                    return result
            except Exception as exc:
                logger.warning("⚠️ facade_post_playwright_threw", error=str(exc))

        # Strategy 2 — Mock (instaloader's single-post API is unreliable
        # without auth; we skip directly to mock unless the user has IG creds)
        try:
            from app.services.scraping.mock_data import get_mock_post
            mock = get_mock_post(url_or_shortcode)
            mock["source"] = "mock"
            mock["success"] = True
            logger.info("⚠️ facade_post_via_mock", target=url_or_shortcode[:80])
            return mock
        except Exception:
            return {
                "success": False,
                "url":     url_or_shortcode,
                "error":   "all_strategies_failed",
                "source":  "none",
            }

    # ── Niche discovery ───────────────────────────────────────────────────

    async def discover_niche_brands(
        self,
        niche: str,
        *,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Discover top brand accounts in a niche."""
        logger.info("🔀 facade_discover_start", niche=niche, limit=limit)

        # Strategy 1 — Playwright (only path that supports real hashtag exploration)
        if _PLAYWRIGHT_AVAILABLE:
            try:
                from app.services.scraping.browser_pool import browser_pool
                pool = browser_pool if browser_pool.is_ready else None
                async with PlaywrightInstagramScraper(
                    max_workers=self.max_workers,
                    pool=pool,
                ) as scraper:
                    brands = await scraper.discover_niche_brands(niche=niche, limit=limit)
                if brands:
                    for b in brands:
                        b["source"] = "playwright"
                    logger.info("✅ facade_discover_via_playwright", niche=niche, count=len(brands))
                    return brands
            except Exception as exc:
                logger.warning("⚠️ facade_discover_playwright_threw", error=str(exc))

        # Strategy 2 — Mock niche brands
        try:
            from app.services.scraping.mock_data import get_mock_niche_brands
            brands = get_mock_niche_brands(niche, limit=limit)
            for b in brands:
                b["source"] = "mock"
            logger.info("⚠️ facade_discover_via_mock", niche=niche, count=len(brands))
            return brands
        except Exception:
            return []
