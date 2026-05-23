"""
Playwright-based Instagram Intelligence Scraper.

Production-grade browser automation engine for Instagram content extraction.
Follows the same architectural patterns as the Facebook scraper:
  - Playwright async_playwright + Chromium
  - Multi-worker browser pool with semaphore
  - Stealth anti-detection injection
  - page.evaluate() data extraction
  - DOM-based fallback pipeline
  - Scroll-based comment extraction
  - Exponential backoff retry logic
  - Structured extraction pipeline
  - Debug logging at every stage

Usage:
    async with PlaywrightInstagramScraper(max_workers=3) as scraper:
        profile = await scraper.scrape_instagram_profile("nike")
        post = await scraper.scrape_single_instagram_post("https://instagram.com/p/ABC123/")
"""

from __future__ import annotations

import asyncio
import random
import re
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("playwright_scraper")

# ---------------------------------------------------------------------------
# Optional Playwright import — module must load even if Playwright is absent
# ---------------------------------------------------------------------------

try:
    from playwright.async_api import (
        Browser,
        BrowserContext,
        Page,
        async_playwright,
    )
    _PLAYWRIGHT_AVAILABLE = True
except ImportError:
    _PLAYWRIGHT_AVAILABLE = False
    Browser = None  # type: ignore[assignment,misc]
    BrowserContext = None  # type: ignore[assignment,misc]
    Page = None  # type: ignore[assignment,misc]
    async_playwright = None  # type: ignore[assignment]
    logger.warning("⚠️ playwright_not_installed", detail="pip install playwright && playwright install chromium")

# ---------------------------------------------------------------------------
# Stealth JS payloads
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Stealth JS payloads — REQUIRED dependency.  This module lives inside the
# same package and is not optional.  Import failure means a real bug; we
# surface it loudly at startup rather than silently degrading every scrape
# to empty results in production.
# ---------------------------------------------------------------------------

from app.services.scraping.stealth_scripts import (  # noqa: E402  (after optional Playwright)
    CLOSE_COOKIE_DIALOG_JS,
    EXTRACT_HASHTAG_POSTS_JS,
    EXTRACT_OG_META_JS,
    EXTRACT_POST_DATA_JS,
    EXTRACT_PROFILE_DATA_JS,
    SCROLL_AND_EXTRACT_COMMENTS_JS,
    STEALTH_JS,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_USER_AGENTS: List[str] = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
]

_BLOCKED_DOMAINS = [
    "google-analytics.com", "googletagmanager.com", "doubleclick.net",
    "facebook.com/tr", "connect.facebook.net", "hotjar.com",
    "analytics.twitter.com", "ads.twitter.com", "static.ads-twitter.com",
    "cdn.segment.com", "api.segment.io", "sentry.io", "bugsnag.com",
]

_POSITIVE_KEYWORDS = {
    "love", "great", "amazing", "beautiful", "perfect", "nice", "good",
    "awesome", "excellent", "wonderful", "fantastic", "brilliant", "superb",
    "حلو", "جميل", "رائع", "ممتاز", "تحفة", "جامد", "شيك", "احلى", "روعة",
}
_NEGATIVE_KEYWORDS = {
    "hate", "bad", "terrible", "awful", "ugly", "worst", "poor", "disappointing",
    "horrible", "waste", "scam", "fake",
    "وحش", "سيء", "غالي", "بطيء", "تأخر", "خسارة", "مزيف",
}
_PURCHASE_INTENT_KEYWORDS = {
    "buy", "order", "price", "cost", "how much", "available", "ship",
    "delivery", "purchase", "want this", "need this",
    "اشتري", "اطلب", "السعر", "بكام", "متاح", "توصيل", "اوردر",
}

# ---------------------------------------------------------------------------
# Niche → hashtag mapping
# ---------------------------------------------------------------------------

_NICHE_HASHTAGS: Dict[str, List[str]] = {
    "sportswear":      ["sportswear", "sportswearegypt", "sportswearbrand", "gymlook", "fitnessfashion"],
    "hijab":           ["hijabfashion", "hijabfashionegypt", "hijabegypt", "modestfashion", "hijabstyle"],
    "luxury":          ["luxuryfashion", "luxuryegypt", "egyptluxury", "fashionluxury", "highfashionegypt"],
    "streetwear":      ["streetwear", "streetwearegypt", "egyptstreetfashion", "streetstyle", "urbanfashion"],
    "abaya":           ["abaya", "abayaegypt", "abayadesign", "abayastyle", "modernabaya"],
    "menswear":        ["menswear", "mensfashionegypt", "egyptmensfashion", "menfashionegypt", "menswearegypt"],
    "womensfashion":   ["womensfashion", "womensfashionegypt", "egyptfashion", "fashionegypt", "cairofashion"],
    "kids":            ["kidsfashion", "kidsfashionegypt", "egyptkidsstyle", "childrenfashion", "babyegypt"],
    "accessories":     ["accessoriesegypt", "jewelryegypt", "egyptaccessories", "handbagegypt", "fashionaccessories"],
    "swimwear":        ["swimwear", "swimwearegypt", "beachfashion", "summerfashion", "swimstyle"],
}

# ---------------------------------------------------------------------------
# Empty / mock result builders (returned when Playwright unavailable)
# ---------------------------------------------------------------------------


def _empty_post(url: str = "", username: str = "", reason: str = "playwright_unavailable") -> Dict[str, Any]:
    return {
        "post_id": "", "shortcode": "", "content_type": "image",
        "caption": "", "hashtags": [], "mentions": [],
        "hook": "", "cta": None,
        "image_url": None, "video_url": None, "thumbnail_url": None, "media": [],
        "likes": 0, "comments_count": 0, "views": 0,
        "posted_at": None, "username": username,
        "followers": 0, "engagement_rate": 0.0, "viral_score": 0.0,
        "audio_name": None, "location": None,
        "is_verified": False, "is_sponsored": False,
        "comments": [],
        "dominant_colors": [], "visual_style": "unknown",
        "design_style": "unknown", "content_category": "unknown",
        "tone_of_voice": "unknown", "psychological_triggers": [],
        "success": False, "error": reason, "url": url,
    }


def _empty_profile(username: str, reason: str = "playwright_unavailable") -> Dict[str, Any]:
    return {
        "username": username, "full_name": "", "biography": "",
        "followers": 0, "following": 0, "post_count": 0,
        "profile_pic_url": None, "is_private": False, "is_business": False,
        "is_verified": False, "external_url": None,
        "posts": [], "sample_captions": [],
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "success": False, "error": reason,
    }


# ---------------------------------------------------------------------------
# Main scraper class
# ---------------------------------------------------------------------------


class PlaywrightInstagramScraper:
    """
    Production Playwright-based Instagram scraper.

    Manages a browser pool with a semaphore to limit concurrent browser contexts.
    Always use as an async context manager:

        async with PlaywrightInstagramScraper(max_workers=3) as scraper:
            result = await scraper.scrape_instagram_profile("brand_username")
    """

    def __init__(
        self,
        max_workers: int = 3,
        *,
        pool: Optional[Any] = None,
    ) -> None:
        """
        Parameters
        ----------
        max_workers:
            Maximum number of concurrent contexts this scraper instance will
            request.  Only used when ``pool`` is None (per-instance mode).
            When ``pool`` is provided, the pool's own semaphore takes over.
        pool:
            Optional ``BrowserPool`` instance.  When provided, the scraper
            shares the pool's long-lived browser and skips launching its own
            Chromium.  Recommended for production (FastAPI lifespan owns the
            pool).  Leave ``None`` for one-off scripts and tests.
        """
        self.settings = get_settings()
        self.max_workers = max_workers
        self._pool = pool
        self._semaphore: asyncio.Semaphore = asyncio.Semaphore(max_workers)
        self._playwright_ctx: Any = None
        self._browser: Optional[Any] = None  # playwright Browser
        self._ready = False

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    async def __aenter__(self) -> "PlaywrightInstagramScraper":
        if not _PLAYWRIGHT_AVAILABLE:
            logger.warning("⚠️ playwright_scraper_noop", reason="playwright not installed")
            return self
        # ── Pool mode ──────────────────────────────────────────────────────
        # When the caller has handed us an app-level BrowserPool, we trust
        # it to own the browser lifecycle.  We mark ourselves ready iff the
        # pool is ready; we do NOT launch a competing browser.
        if self._pool is not None:
            self._ready = bool(getattr(self._pool, "is_ready", False))
            if self._ready:
                logger.info(
                    "🚀 playwright_scraper_ready_via_pool",
                    max_workers=self.max_workers,
                )
            else:
                logger.warning("⚠️ playwright_scraper_pool_not_ready")
            return self
        # ── Per-instance mode (scripts/tests) ──────────────────────────────
        try:
            self._playwright_ctx = await async_playwright().start()
            self._browser = await self._launch_browser()
            self._ready = True
            logger.info("🚀 playwright_scraper_ready", max_workers=self.max_workers)
        except Exception as exc:
            logger.error("❌ playwright_scraper_init_failed", error=str(exc))
            self._ready = False
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        # In pool mode, the pool owns the browser; we never close it here.
        if self._pool is not None:
            self._ready = False
            return
        try:
            if self._browser:
                await self._browser.close()
            if self._playwright_ctx:
                await self._playwright_ctx.stop()
        except Exception as exc:
            logger.warning("⚠️ playwright_scraper_teardown_error", error=str(exc))
        self._ready = False

    # ------------------------------------------------------------------
    # Context acquisition — unified for both pool & per-instance mode
    # ------------------------------------------------------------------

    @asynccontextmanager
    async def _acquired_context(self) -> AsyncIterator[Any]:
        """
        Yield a fresh ``BrowserContext`` regardless of pool vs per-instance
        mode.  Acquires the right semaphore, creates the context, ensures
        cleanup on exit.

        Usage::

            async with self._acquired_context() as context:
                page = await self._new_page(context)
                ...
        """
        if self._pool is not None:
            # Pool mode — delegate semaphore + context lifecycle to the pool.
            async with self._pool.acquire_context() as ctx:
                yield ctx
        else:
            # Per-instance mode — use the local semaphore + raw _create_context.
            async with self._semaphore:
                ctx = await self._create_context(self._browser)
                try:
                    yield ctx
                finally:
                    try:
                        await ctx.close()
                    except Exception as exc:
                        logger.warning("⚠️ context_close_error", error=str(exc))

    # ------------------------------------------------------------------
    # Browser management
    # ------------------------------------------------------------------

    async def _launch_browser(self) -> Any:
        """Launch Chromium with stealth arguments."""
        return await self._playwright_ctx.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-accelerated-2d-canvas",
                "--no-first-run",
                "--no-zygote",
                "--disable-gpu",
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--window-size=1366,768",
            ],
        )

    async def _create_context(self, browser: Any) -> Any:
        """Create a BrowserContext with randomised fingerprint."""
        import os
        from pathlib import Path
        viewport = random.choice([
            {"width": 1366, "height": 768},
            {"width": 1920, "height": 1080},
        ])
        kwargs: dict = dict(
            viewport=viewport,
            user_agent=random.choice(_USER_AGENTS),
            locale="en-US",
            timezone_id="America/New_York",
            extra_http_headers={
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "DNT": "1",
                "Sec-Fetch-Mode": "navigate",
            },
            java_script_enabled=True,
            bypass_csp=True,
        )
        # Load saved Instagram session if available
        state_path = os.environ.get(
            "INSTAGRAM_STORAGE_STATE_PATH",
            str(Path(__file__).parent / "ig_state.json"),
        )
        if Path(state_path).exists():
            kwargs["storage_state"] = state_path
            logger.info("🔑 loading_ig_session", path=state_path)
        return await browser.new_context(**kwargs)

    async def _new_page(self, context: Any) -> Any:
        """Create a new page with stealth scripts and route blocking."""
        page = await context.new_page()
        await self._inject_stealth(page)
        return page

    async def _inject_stealth(self, page: Any) -> None:
        """Inject anti-detection script and block trackers/media."""
        await page.add_init_script(STEALTH_JS)

        async def _block_handler(route: Any, request: Any) -> None:
            resource_type = request.resource_type
            url = request.url

            # Block tracking pixels and analytics
            if any(domain in url for domain in _BLOCKED_DOMAINS):
                await route.abort()
                return

            # Block large media to speed up loading (images/fonts/media)
            if resource_type in ("image", "media", "font"):
                # Allow only if it's clearly a profile pic or thumbnail we need
                if "profile_pic" in url or "thumbnail" in url or "cdninstagram" in url:
                    await route.continue_()
                    return
                await route.abort()
                return

            await route.continue_()

        await page.route("**/*", _block_handler)

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    async def _navigate_with_retry(
        self,
        page: Any,
        url: str,
        max_retries: int = 3,
    ) -> bool:
        """Navigate to URL with exponential backoff retry. Returns True on success."""
        for attempt in range(max_retries):
            try:
                logger.info("🌐 navigating", url=url, attempt=attempt + 1)
                await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
                await self._close_privacy_dialogs(page)
                await self._random_delay(1.5, 3.0)
                logger.info("✅ navigation_success", url=url)
                return True
            except Exception as exc:
                wait_s = 2 ** (attempt + 1)
                logger.warning(
                    "⚠️ navigation_retry",
                    url=url,
                    attempt=attempt + 1,
                    wait_s=wait_s,
                    error=str(exc),
                )
                await asyncio.sleep(wait_s)
        logger.error("❌ navigation_failed", url=url, max_retries=max_retries)
        return False

    async def _wait_for_content(self, page: Any, url_type: str) -> None:
        """Wait for content-specific selectors after navigation."""
        selectors_map = {
            "post":    ["article", "div[role='dialog']", "meta[property='og:description']"],
            "profile": ["header", "div._aa_8", "meta[name='description']"],
            "hashtag": ["article", "div._aabd", "a[href*='/p/']"],
        }
        selectors = selectors_map.get(url_type, ["body"])
        for sel in selectors:
            try:
                await page.wait_for_selector(sel, timeout=8_000)
                return
            except Exception:
                continue

    # ------------------------------------------------------------------
    # Data extraction
    # ------------------------------------------------------------------

    async def _extract_post_data(self, page: Any, url: str) -> Dict[str, Any]:
        """Extract structured post data from the current page."""
        logger.info("📊 extracting_post_data", url=url)
        raw: Dict[str, Any] = {}

        try:
            result = await page.evaluate(EXTRACT_POST_DATA_JS)
            source = result.get("source", "unknown")
            # JS returns flat canonical shape — no nested "data" key
            data = result if result.get("shortcode") or result.get("post_id") else (result.get("data") or {})
            logger.info("📊 post_extraction_source", source=source, has_data=bool(data))

            if source in ("sharedData", "additionalData", "initialData") and data:
                raw = self._parse_shared_data_post(data)
            elif source == "jsonScript" and data:
                raw = self._parse_json_script_post(data)
            elif source in ("dom", "domFallback") and data:
                raw = self._parse_dom_fallback_post(data)
            else:
                logger.warning("⚠️ post_data_source_unhandled", source=source)
                raw = {}

        except Exception as exc:
            logger.error("❌ post_data_extraction_error", url=url, error=str(exc))
            raw = {}

        if not raw.get("caption") and not raw.get("image_url"):
            # Last-resort DOM scrape
            try:
                raw = await self._dom_scrape_post(page)
            except Exception as exc:
                logger.warning("⚠️ dom_fallback_failed", error=str(exc))

        # ── OG-meta last-resort fallback ──────────────────────────────────
        # Survives the logged-out wall.  Even when sharedData and DOM
        # extraction both return empty (which is common for anonymous
        # browsers since late 2023), Instagram still serves a full set of
        # <meta property="og:*"> tags for the post — Facebook/Twitter
        # previews require it.  Harvesting OG meta typically recovers
        # caption + image + video URL + owner.
        if not raw.get("caption") and not raw.get("image_url"):
            try:
                og_result = await page.evaluate(EXTRACT_OG_META_JS)
                og_data = og_result.get("data") if og_result else None
                if og_data:
                    raw = self._parse_og_meta_post(og_data, url=url)
                    logger.info("✅ post_data_via_og_meta",
                                shortcode=raw.get("shortcode"),
                                has_caption=bool(raw.get("caption")),
                                has_image=bool(raw.get("image_url")))
            except Exception as exc:
                logger.warning("⚠️ og_meta_extract_failed", error=str(exc))

        shortcode = self._parse_shortcode_from_url(url) or raw.get("shortcode", "")
        raw["shortcode"] = shortcode
        raw["url"] = url
        return raw

    def _parse_og_meta_post(self, og: Dict[str, Any], *, url: str) -> Dict[str, Any]:
        """
        Build a canonical post dict from OG-meta JS extraction results.

        OG-meta gives us caption, image, optional video, owner — but NOT
        likes/comments counts (Instagram strips those for anonymous OG
        consumers).  We default counts to 0 and let downstream code know
        the post is partial via ``source = 'og_meta'``.
        """
        og_type = (og.get("type") or "").lower()
        is_video = "video" in og_type
        return {
            "post_id":        og.get("shortcode") or "",
            "shortcode":      og.get("shortcode") or "",
            "content_type":   "video" if is_video else "image",
            "caption":        og.get("caption") or "",
            "image_url":      og.get("image") or og.get("thumbnail") or "",
            "video_url":      og.get("video_url") or "",
            "thumbnail_url":  og.get("thumbnail") or og.get("image") or "",
            "likes":          0,           # not in OG meta — will be enriched if visible elsewhere
            "comments_count": 0,
            "views":          0,
            "posted_at":      og.get("published_at") or None,
            "username":       og.get("username") or "",
            "is_verified":    False,
            "location":       None,
            "source":         "og_meta",
            "url":            url,
        }

    def _parse_shared_data_post(self, media: Dict[str, Any]) -> Dict[str, Any]:
        """Parse the graphql.shortcode_media object from _sharedData."""
        caption_edges = (
            media.get("edge_media_to_caption", {}).get("edges") or []
        )
        caption = caption_edges[0]["node"]["text"] if caption_edges else media.get("caption", "")
        owner = media.get("owner", {})
        liked_by = media.get("edge_media_preview_like", {}) or media.get("edge_liked_by", {})
        comments_info = media.get("edge_media_to_parent_comment", {}) or media.get("edge_media_to_comment", {})
        display_resources = media.get("display_resources", [])
        image_url = display_resources[-1]["src"] if display_resources else media.get("display_url", "")
        is_video = media.get("is_video", False)
        return {
            "post_id": media.get("id", ""),
            "shortcode": media.get("shortcode", ""),
            "content_type": "video" if is_video else "image",
            "caption": caption or "",
            "image_url": image_url,
            "video_url": media.get("video_url", ""),
            "thumbnail_url": media.get("thumbnail_src", ""),
            "likes": liked_by.get("count", 0),
            "comments_count": comments_info.get("count", 0),
            "views": media.get("video_view_count", 0),
            "posted_at": datetime.fromtimestamp(media.get("taken_at_timestamp", 0), tz=timezone.utc).isoformat()
                         if media.get("taken_at_timestamp") else None,
            "username": owner.get("username", ""),
            "is_verified": owner.get("is_verified", False),
            "location": (media.get("location") or {}).get("name", None),
            "audio_name": (media.get("clips_music_attribution_info") or {}).get("song_name", None),
            "followers": owner.get("edge_followed_by", {}).get("count", 0),
        }

    def _parse_json_script_post(self, props: Dict[str, Any]) -> Dict[str, Any]:
        """Parse post data found in inline JSON script require() blocks."""
        media = props.get("media") or props.get("post") or props
        return self._parse_shared_data_post(media) if isinstance(media, dict) else {}

    def _parse_dom_fallback_post(self, dom_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse post data from DOM/meta tags (JS canonical shape passed through)."""
        ts = dom_data.get("posted_at") or dom_data.get("timestamp") or 0
        posted_at = None
        if ts and str(ts).isdigit() and int(ts) > 0:
            posted_at = datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
        sc = dom_data.get("shortcode", "")
        return {
            "post_id":        dom_data.get("post_id", "") or sc,
            "shortcode":      sc,
            "content_type":   dom_data.get("content_type", "image"),
            "caption":        dom_data.get("caption", ""),
            "image_url":      dom_data.get("image_url", "") or dom_data.get("thumbnail_url", ""),
            "video_url":      dom_data.get("video_url", ""),
            "thumbnail_url":  dom_data.get("thumbnail_url", "") or dom_data.get("image_url", ""),
            "likes":          dom_data.get("likes", 0),
            "comments_count": dom_data.get("comments_count", 0),
            "saves":          dom_data.get("saves", 0),
            "shares":         dom_data.get("shares", 0),
            "views":          dom_data.get("views", 0),
            "posted_at":      posted_at,
            "username":       dom_data.get("username", ""),
            "is_verified":    dom_data.get("is_verified", False),
            "location":       dom_data.get("location") or None,
            "audio_name":     dom_data.get("audio_name") or None,
            "followers":      dom_data.get("followers", 0),
        }

    async def _dom_scrape_post(self, page: Any) -> Dict[str, Any]:
        """Hard fallback: scrape post fields directly via page.evaluate."""
        return await page.evaluate("""
        (function() {
            var get = function(sel, attr) {
                var el = document.querySelector(sel);
                return el ? (attr ? el.getAttribute(attr) : el.textContent) : '';
            };
            return {
                caption: get('meta[property="og:description"]', 'content') || '',
                image_url: get('meta[property="og:image"]', 'content') || '',
                video_url: get('meta[property="og:video"]', 'content') || '',
                content_type: (get('meta[property="og:type"]', 'content') || 'image'),
                username: (function() {
                    var t = get('meta[property="og:title"]', 'content') || '';
                    var m = t.match(/@(\\w+)/);
                    return m ? m[1] : '';
                })(),
            };
        })()
        """)

    async def _extract_profile_data(self, page: Any, username: str) -> Dict[str, Any]:
        """Extract structured profile data from the current profile page."""
        logger.info("📍 extracting_profile_data", username=username)
        raw: Dict[str, Any] = {}

        try:
            result = await page.evaluate(EXTRACT_PROFILE_DATA_JS)
            source = result.get("source", "unknown")
            logger.info("📍 profile_extraction_source", source=source, username=username)

            if source in ("sharedData", "initialData", "jsonScript") and result.get("posts") is not None:
                raw = self._parse_shared_data_profile(result)
            elif source in ("dom", "domFallback", "jsonLd"):
                raw = self._parse_dom_fallback_profile(result, username)
            else:
                logger.warning("⚠️ profile_data_unhandled_source", source=source, username=username)

        except Exception as exc:
            logger.error("❌ profile_data_extraction_error", username=username, error=str(exc))

        if not raw:
            raw = {"username": username}

        post_count = len(raw.get("posts", []))
        logger.info("🔎 detected_posts", username=username, post_count=post_count)
        return raw

    def _parse_shared_data_profile(self, user: Dict[str, Any]) -> Dict[str, Any]:
        """Parse profile data from _sharedData/initialData (raw GraphQL or pre-processed JS output)."""
        # JS extraction scripts return pre-processed canonical shape (posts already built)
        if "posts" in user and not user.get("edge_owner_to_timeline_media"):
            return {
                "username":        user.get("username", ""),
                "full_name":       user.get("full_name", ""),
                "biography":       user.get("biography", ""),
                "followers":       user.get("followers", 0),
                "following":       user.get("following", 0),
                "post_count":      user.get("post_count", 0),
                "profile_pic_url": user.get("profile_pic_url", ""),
                "is_private":      user.get("is_private", False),
                "is_business":     user.get("is_business", False),
                "is_verified":     user.get("is_verified", False),
                "external_url":    user.get("external_url", None),
                "posts": [
                    {
                        "shortcode":      p.get("shortcode", ""),
                        "url":            f"https://www.instagram.com/p/{p.get('shortcode', '')}/",
                        "thumbnail_url":  p.get("image_url") or p.get("thumbnail_src", ""),
                        "caption":        p.get("caption", ""),
                        "likes":          p.get("likes", 0),
                        "comments_count": p.get("comments_count", 0),
                        "is_video":       p.get("is_video", False),
                        "posted_at":      datetime.fromtimestamp(p["timestamp"], tz=timezone.utc).isoformat()
                                          if p.get("timestamp") else None,
                        "views":          p.get("views", 0),
                    }
                    for p in user.get("posts", [])
                ],
            }

        # Raw Instagram GraphQL shape
        edge_media = user.get("edge_owner_to_timeline_media", {})
        edges = edge_media.get("edges", [])
        posts = []
        for e in edges:
            n = e.get("node", {})
            caption_edges = n.get("edge_media_to_caption", {}).get("edges", [])
            caption = caption_edges[0]["node"]["text"] if caption_edges else ""
            posts.append({
                "shortcode":      n.get("shortcode", ""),
                "url":            f"https://www.instagram.com/p/{n.get('shortcode', '')}/",
                "thumbnail_url":  n.get("thumbnail_src") or n.get("display_url", ""),
                "caption":        caption,
                "likes":          n.get("edge_liked_by", {}).get("count", 0),
                "comments_count": n.get("edge_media_to_comment", {}).get("count", 0),
                "is_video":       n.get("is_video", False),
                "posted_at":      datetime.fromtimestamp(n.get("taken_at_timestamp", 0), tz=timezone.utc).isoformat()
                                  if n.get("taken_at_timestamp") else None,
                "views":          n.get("video_view_count", 0),
            })

        followers_info = user.get("edge_followed_by", {})
        following_info = user.get("edge_follow", {})
        return {
            "username":        user.get("username", ""),
            "full_name":       user.get("full_name", ""),
            "biography":       user.get("biography", ""),
            "followers":       followers_info.get("count", 0),
            "following":       following_info.get("count", 0),
            "post_count":      edge_media.get("count", 0),
            "profile_pic_url": user.get("profile_pic_url_hd") or user.get("profile_pic_url", ""),
            "is_private":      user.get("is_private", False),
            "is_business":     user.get("is_business_account", False),
            "is_verified":     user.get("is_verified", False),
            "external_url":    user.get("external_url", None),
            "posts":           posts,
        }

    def _parse_dom_fallback_profile(self, dom_data: Dict[str, Any], username: str) -> Dict[str, Any]:
        """Parse minimal profile data from DOM-scraped meta tags."""
        dom_posts = dom_data.get("posts", [])
        posts = [
            {
                "shortcode":      p.get("shortcode", ""),
                "url":            p.get("url") or (f"https://www.instagram.com/p/{p.get('shortcode', '')}/"),
                "thumbnail_url":  p.get("image_url") or p.get("thumbnail_src") or p.get("thumbnail"),
                "caption":        p.get("caption", ""),
                "likes":          p.get("likes", 0),
                "comments_count": p.get("comments_count", 0),
                "is_video":       p.get("is_video", False),
                "posted_at":      datetime.fromtimestamp(p["timestamp"], tz=timezone.utc).isoformat()
                                  if p.get("timestamp") else None,
                "views":          p.get("views", 0),
            }
            for p in dom_posts
        ]
        return {
            "username": username,
            "full_name": dom_data.get("full_name", ""),
            "biography": dom_data.get("biography", ""),
            "followers": dom_data.get("followers", 0),
            "following": 0,
            "post_count": dom_data.get("post_count", len(posts)),
            "profile_pic_url": None,
            "is_private": False,
            "is_business": False,
            "is_verified": False,
            "external_url": None,
            "posts": posts,
        }

    async def _extract_comments(self, page: Any, limit: int = 50) -> List[Dict[str, Any]]:
        """Extract and classify comments from the current post page."""
        logger.info("💬 extracting_comments", limit=limit)
        raw_comments: List[Dict[str, Any]] = []

        try:
            raw_comments = await page.evaluate(SCROLL_AND_EXTRACT_COMMENTS_JS) or []
        except Exception as exc:
            logger.warning("⚠️ comment_extraction_error", error=str(exc))
            return []

        enriched: List[Dict[str, Any]] = []
        for c in raw_comments[:limit]:
            text = c.get("comment", "") or ""
            enriched.append({
                "username": c.get("username", ""),
                "comment": text,
                "likes": c.get("likes", 0),
                "replies": c.get("replies", 0),
                **self._classify_comment(text),
            })

        logger.info("💬 comments_extracted", count=len(enriched))
        return enriched

    def _classify_comment(self, text: str) -> Dict[str, Any]:
        """Rule-based sentiment + intent classification for a single comment."""
        lower = text.lower()
        words = set(lower.split())

        # Sentiment
        pos_hits = len(words & _POSITIVE_KEYWORDS)
        neg_hits = len(words & _NEGATIVE_KEYWORDS)
        if pos_hits > neg_hits:
            sentiment = "positive"
            emotion = "joy"
        elif neg_hits > pos_hits:
            sentiment = "negative"
            emotion = "frustration"
        else:
            sentiment = "neutral"
            emotion = "neutral"

        # Intent
        is_question = "?" in text
        if any(kw in lower for kw in _PURCHASE_INTENT_KEYWORDS):
            intent = "purchase_intent"
        elif is_question:
            intent = "question"
        elif sentiment == "positive":
            intent = "praise"
        elif sentiment == "negative":
            intent = "complaint"
        else:
            intent = "general"

        return {
            "sentiment": sentiment,
            "intent": intent,
            "emotion": emotion,
            "is_question": is_question,
        }

    async def _extract_hashtag_posts(
        self,
        page: Any,
        hashtag: str,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """Extract post stubs from a hashtag explore page."""
        logger.info("🏷️ extracting_hashtag_posts", hashtag=hashtag)
        try:
            posts = await page.evaluate(EXTRACT_HASHTAG_POSTS_JS) or []
            logger.info("🏷️ hashtag_posts_found", hashtag=hashtag, count=len(posts))
            return posts[:limit]
        except Exception as exc:
            logger.error("❌ hashtag_extraction_error", hashtag=hashtag, error=str(exc))
            return []

    # ------------------------------------------------------------------
    # Post-processing & enrichment
    # ------------------------------------------------------------------

    def _enrich_post(
        self,
        raw: Dict[str, Any],
        username: str = "",
        followers: int = 0,
    ) -> Dict[str, Any]:
        """Compute derived fields and return a fully-shaped post dict."""
        caption: str = raw.get("caption", "") or ""
        effective_username = raw.get("username") or username
        effective_followers = raw.get("followers") or followers or 1

        # Hook extraction (inline — avoids circular import with hook_extractor)
        hook = self._extract_hook_text(caption)
        cta = self._detect_cta(caption)

        # Hashtags & mentions
        hashtags = re.findall(r"#\w+", caption)
        mentions = re.findall(r"@\w+", caption)

        # Engagement
        likes = int(raw.get("likes", 0) or 0)
        comments_count = int(raw.get("comments_count", 0) or 0)
        engagement_rate = round((likes + comments_count) / max(effective_followers, 1) * 100, 4)
        viral_score = round(min(100.0, (engagement_rate / 2.5) * 50), 2)

        # Psychological triggers
        triggers = self._detect_psychological_triggers(caption)

        # Tone & category
        tone = self._detect_tone_of_voice(caption)
        category = self._detect_content_category(caption)
        design_style = self._detect_design_style(caption, raw.get("content_type", "image"))
        visual_style = self._detect_visual_style(caption)

        is_sponsored = any(
            kw in caption.lower()
            for kw in ["#ad", "#sponsored", "#promotion", "#paid", "in partnership", "paid partnership"]
        )

        return {
            "post_id": raw.get("post_id", ""),
            "shortcode": raw.get("shortcode", ""),
            "content_type": raw.get("content_type", "image"),
            "caption": caption,
            "hashtags": hashtags,
            "mentions": mentions,
            "hook": hook,
            "cta": cta,
            "image_url": raw.get("image_url") or raw.get("thumbnail_url"),
            "video_url": raw.get("video_url"),
            "thumbnail_url": raw.get("thumbnail_url"),
            "media": raw.get("media", []),
            "likes": likes,
            "comments_count": comments_count,
            "views": int(raw.get("views", 0) or 0),
            "posted_at": raw.get("posted_at"),
            "username": effective_username,
            "followers": effective_followers,
            "engagement_rate": engagement_rate,
            "viral_score": viral_score,
            "audio_name": raw.get("audio_name"),
            "location": raw.get("location"),
            "is_verified": bool(raw.get("is_verified", False)),
            "is_sponsored": is_sponsored,
            "comments": raw.get("comments", []),
            "dominant_colors": raw.get("dominant_colors", []),
            "visual_style": visual_style,
            "design_style": design_style,
            "content_category": category,
            "tone_of_voice": tone,
            "psychological_triggers": triggers,
            "success": True,
        }

    @staticmethod
    def _extract_hook_text(caption: str, max_chars: int = 120) -> str:
        """Extract opening hook sentence from caption."""
        if not caption:
            return ""
        caption = caption.strip()
        for sep in ["\n", ".", "!", "?"]:
            idx = caption.find(sep)
            if 0 < idx <= max_chars:
                return caption[: idx + 1].strip()
        return caption[:max_chars].strip()

    @staticmethod
    def _detect_cta(caption: str) -> Optional[str]:
        """Detect the most prominent call-to-action type."""
        if not caption:
            return None
        lower = caption.lower()
        cta_map = [
            (["link in bio", "لينك في البايو", "اضغط الرابط", "bio link"], "link_in_bio"),
            (["اطلب", "احجز", "اشتري", "order", "shop now", "buy now", "اوردر"], "buy_now"),
            (["تواصل", "كلمنا", "dm", "message", "واتساب", "whatsapp", "contact"], "contact"),
            (["تعليق", "comment", "علق", "اكتب"], "comment"),
            (["شارك", "share", "بعت", "tag"], "share"),
            (["تابع", "follow", "subscribe", "اشترك"], "follow"),
        ]
        for keywords, cta_type in cta_map:
            if any(kw in lower for kw in keywords):
                return cta_type
        return None

    @staticmethod
    def _detect_psychological_triggers(caption: str) -> List[str]:
        """Detect which psychological triggers appear in the caption."""
        if not caption:
            return []
        lower = caption.lower()
        triggers: List[str] = []
        checks = {
            "social_proof":  ["كلهم", "الجميع", "best seller", "الاكثر مبيعا", "rated", "reviews", "everyone"],
            "urgency":       ["اخر فرصة", "limited time", "ends soon", "اليوم بس", "محدود", "hurry", "last chance"],
            "fomo":          ["لا تفوتك", "don't miss", "exclusive access", "حصري", "قبل ما ينتهي"],
            "aspiration":    ["dream", "حلم", "luxury", "فاخر", "premium", "احلى", "الافضل", "أفضل"],
            "curiosity":     ["السر", "اكتشف", "هل تعرف", "secret", "discover", "did you know", "what if"],
        }
        for trigger, keywords in checks.items():
            if any(kw in lower for kw in keywords):
                triggers.append(trigger)
        return triggers

    @staticmethod
    def _detect_tone_of_voice(caption: str) -> str:
        """Classify the dominant tone of the caption."""
        if not caption:
            return "informational"
        lower = caption.lower()
        if any(kw in lower for kw in ["😂", "🤣", "lol", "funny", "هههه", "😆", "joke"]):
            return "humorous"
        if any(kw in lower for kw in ["dream", "inspire", "حلم", "الهم", "يلهم", "believe", "motivation"]):
            return "inspirational"
        if any(kw in lower for kw in ["اشتري", "buy", "order", "shop", "sale", "خصم", "offer", "عرض"]):
            return "promotional"
        if any(kw in lower for kw in ["lifestyle", "daily", "everyday", "يومي", "حياة", "عيش"]):
            return "lifestyle"
        return "informational"

    @staticmethod
    def _detect_content_category(caption: str) -> str:
        """Classify the content category from caption keywords."""
        if not caption:
            return "general"
        lower = caption.lower()
        categories = [
            ("product_launch",   ["new", "new collection", "just dropped", "كولكشن جديد", "لانش", "launch"]),
            ("sale_promotion",   ["sale", "خصم", "discount", "off", "offer", "عرض", "تخفيض"]),
            ("styling_tips",     ["how to", "style tips", "ازاي", "طريقة", "نصيحة", "تيبس"]),
            ("lifestyle",        ["lifestyle", "daily", "everyday", "ootd", "يومي", "لوك"]),
            ("behind_the_scenes", ["bts", "behind", "making of", "كواليس", "عمل"]),
            ("testimonial",      ["review", "تقييم", "مراجعة", "customer", "عميل", "feedback"]),
            ("user_generated",   ["repost", "regram", "تصوير", "tagged", "feature"]),
        ]
        for category, keywords in categories:
            if any(kw in lower for kw in keywords):
                return category
        return "general"

    @staticmethod
    def _detect_design_style(caption: str, content_type: str) -> str:
        """Infer design style from caption and content type cues."""
        if not caption:
            return "standard"
        lower = caption.lower()
        if any(kw in lower for kw in ["minimal", "clean", "simple", "بسيط", "مينيمال"]):
            return "minimalist"
        if any(kw in lower for kw in ["luxury", "فاخر", "premium", "راقي", "elegant"]):
            return "luxury"
        if any(kw in lower for kw in ["bold", "vibrant", "colorful", "ملون", "جريء"]):
            return "bold"
        if content_type == "video":
            return "video_forward"
        return "standard"

    @staticmethod
    def _detect_visual_style(caption: str) -> str:
        """Infer visual style from caption context."""
        if not caption:
            return "unknown"
        lower = caption.lower()
        if any(kw in lower for kw in ["flat lay", "flatlays", "فلات لي"]):
            return "flat_lay"
        if any(kw in lower for kw in ["portrait", "selfie", "face", "وجه", "بورتريه"]):
            return "portrait"
        if any(kw in lower for kw in ["outdoor", "street", "خارج", "ستريت"]):
            return "outdoor"
        if any(kw in lower for kw in ["studio", "استوديو", "white background"]):
            return "studio"
        return "lifestyle"

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    async def _random_delay(self, min_s: float, max_s: float) -> None:
        """Async sleep for a random duration between min_s and max_s seconds."""
        delay = random.uniform(
            max(min_s, self.settings.scrape_min_delay * 0.5),
            max(max_s, self.settings.scrape_max_delay * 0.5),
        )
        await asyncio.sleep(delay)

    @staticmethod
    async def _human_scroll(page: Any, steps: int = 5, scroll_px: int = 400) -> None:
        """Simulate human-like scrolling through the page."""
        for _ in range(steps):
            px = scroll_px + random.randint(-50, 50)
            await page.evaluate(f"window.scrollBy(0, {px})")
            await asyncio.sleep(random.uniform(0.8, 1.8))

    @staticmethod
    async def _move_mouse_naturally(page: Any) -> None:
        """Move the mouse in a natural-looking arc across the viewport."""
        try:
            start_x = random.randint(100, 400)
            start_y = random.randint(100, 400)
            end_x = random.randint(500, 1200)
            end_y = random.randint(200, 700)
            steps = random.randint(8, 20)
            for i in range(steps):
                t = i / steps
                x = int(start_x + (end_x - start_x) * t + random.randint(-10, 10))
                y = int(start_y + (end_y - start_y) * t + random.randint(-10, 10))
                await page.mouse.move(x, y)
                await asyncio.sleep(random.uniform(0.02, 0.08))
        except Exception:
            pass

    @staticmethod
    async def _close_privacy_dialogs(page: Any) -> None:
        """Dismiss cookie / notification / login dialogs — never crashes."""
        try:
            await page.evaluate(CLOSE_COOKIE_DIALOG_JS)
        except Exception:
            pass

        # Explicit Playwright locator attempts for common dialogs
        dialog_buttons = [
            'button:has-text("Accept All")',
            'button:has-text("Accept")',
            'button:has-text("Allow")',
            'button:has-text("Not Now")',
            'button:has-text("Cancel")',
            '[aria-label="Close"]',
        ]
        for selector in dialog_buttons:
            try:
                btn = page.locator(selector).first
                if await btn.is_visible(timeout=1_500):
                    await btn.click(timeout=2_000)
                    await asyncio.sleep(0.4)
                    break
            except Exception:
                continue

    # ------------------------------------------------------------------
    # URL / identifier helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_shortcode_from_url(url: str) -> Optional[str]:
        """Extract Instagram post shortcode from a URL."""
        match = re.search(r"instagram\.com/(?:p|reel|tv)/([A-Za-z0-9_-]+)", url)
        return match.group(1) if match else None

    @staticmethod
    def _normalize_identifier(url_or_username: str) -> Tuple[str, str]:
        """
        Classify and normalise an identifier string.

        Returns (type, value) where type is one of:
            'post'    — Instagram post/reel URL
            'profile' — username (clean, no @)
        """
        s = url_or_username.strip()

        # Full post/reel URL
        if re.search(r"instagram\.com/(?:p|reel|tv)/", s):
            return "post", s

        # URL that looks like a profile
        profile_match = re.search(r"instagram\.com/([A-Za-z0-9_.]+)/?$", s)
        if profile_match:
            return "profile", profile_match.group(1)

        # Bare shortcode (11 chars, base64url alphabet)
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
            return "post", f"https://www.instagram.com/p/{s}/"

        # Strip @ and treat as username
        return "profile", s.lstrip("@")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def scrape_single_instagram_post(
        self,
        url_or_shortcode: str,
    ) -> Dict[str, Any]:
        """
        Scrape a single Instagram post by URL or shortcode.
        Returns a fully-enriched post dict.
        """
        if not _PLAYWRIGHT_AVAILABLE or not self._ready:
            logger.warning("⚠️ playwright_unavailable_post", target=url_or_shortcode)
            return _empty_post(url=url_or_shortcode, reason="playwright_unavailable")

        id_type, value = self._normalize_identifier(url_or_shortcode)
        if id_type == "profile":
            # Treat as shortcode
            value = f"https://www.instagram.com/p/{value}/"
        url = value if value.startswith("http") else f"https://www.instagram.com/p/{value}/"

        logger.info("📸 scraping_post", url=url)

        try:
            async with self._acquired_context() as context:
                page = await self._new_page(context)
                success = await self._navigate_with_retry(page, url)
                if not success:
                    return _empty_post(url=url, reason="navigation_failed")

                await self._wait_for_content(page, "post")
                await self._move_mouse_naturally(page)

                raw = await self._extract_post_data(page, url)
                comments = await self._extract_comments(page, limit=30)
                raw["comments"] = comments

                enriched = self._enrich_post(raw, username=raw.get("username", ""), followers=raw.get("followers", 0))
                logger.info("✅ post_scraped", shortcode=enriched.get("shortcode"), username=enriched.get("username"))
                return enriched
        except Exception as exc:
            logger.error("❌ post_scrape_failed", url=url, error=str(exc))
            return _empty_post(url=url, reason=str(exc))

    async def scrape_multiple_instagram_posts(
        self,
        urls: List[str],
        concurrency: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Scrape multiple Instagram posts concurrently.
        Individual failures are caught and returned as empty result dicts.
        """
        if not _PLAYWRIGHT_AVAILABLE or not self._ready:
            return [_empty_post(url=u, reason="playwright_unavailable") for u in urls]

        sem = asyncio.Semaphore(min(concurrency, self.max_workers))

        async def _scrape_one(url: str) -> Dict[str, Any]:
            async with sem:
                try:
                    return await self.scrape_single_instagram_post(url)
                except Exception as exc:
                    logger.warning("⚠️ multi_post_individual_failure", url=url, error=str(exc))
                    return _empty_post(url=url, reason=str(exc))

        logger.info("📸 scraping_multiple_posts", count=len(urls), concurrency=concurrency)
        tasks = [asyncio.create_task(_scrape_one(u)) for u in urls]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        success_count = sum(1 for r in results if isinstance(r, dict) and r.get("success"))
        logger.info("✅ multiple_posts_done", total=len(urls), success=success_count)
        return list(results)

    async def scrape_instagram_profile(
        self,
        username: str,
        post_limit: int = 12,
    ) -> Dict[str, Any]:
        """
        Scrape a complete Instagram profile including top posts and comments.
        Returns a rich profile dict.
        """
        if not _PLAYWRIGHT_AVAILABLE or not self._ready:
            logger.warning("⚠️ playwright_unavailable_profile", username=username)
            return _empty_profile(username, reason="playwright_unavailable")

        # Normalise username
        username = username.strip().lstrip("@")
        if "instagram.com/" in username:
            _, username = self._normalize_identifier(username)

        profile_url = f"https://www.instagram.com/{username}/"
        logger.info("📍 opening_instagram_profile", username=username, url=profile_url)

        try:
            async with self._acquired_context() as context:
                page = await self._new_page(context)
                success = await self._navigate_with_retry(page, profile_url)
                if not success:
                    return _empty_profile(username, reason="navigation_failed")

                await self._wait_for_content(page, "profile")
                await self._move_mouse_naturally(page)

                # Scroll to load more posts
                await self._human_scroll(page, steps=3, scroll_px=500)
                await self._random_delay(1.0, 2.5)
                await self._human_scroll(page, steps=2, scroll_px=450)

                profile_raw = await self._extract_profile_data(page, username)
                followers = profile_raw.get("followers", 0)

                # Enrich each post stub (up to post_limit)
                raw_posts = profile_raw.get("posts", [])[:post_limit]
                post_count = len(raw_posts)
                logger.info("🔎 detected_profile_posts", username=username, post_count=post_count)

                enriched_posts: List[Dict[str, Any]] = []
                for i, post_stub in enumerate(raw_posts):
                    post_url = post_stub.get("url", "")
                    if not post_url:
                        continue
                    try:
                        # Navigate to each post for deep extraction + comments
                        post_page = await self._new_page(context)
                        nav_ok = await self._navigate_with_retry(post_page, post_url)
                        if nav_ok:
                            await self._wait_for_content(post_page, "post")
                            post_raw = await self._extract_post_data(post_page, post_url)
                            post_raw.setdefault("thumbnail_url", post_stub.get("thumbnail_url"))
                            # Merge profile-level data into stub if post extraction missed it
                            if not post_raw.get("username"):
                                post_raw["username"] = username
                            if not post_raw.get("followers"):
                                post_raw["followers"] = followers
                            comments = await self._extract_comments(post_page, limit=30)
                            post_raw["comments"] = comments
                            await post_page.close()
                        else:
                            # Fallback: use the stub from profile page
                            post_raw = {
                                **post_stub,
                                "username": username,
                                "followers": followers,
                                "comments": [],
                            }
                        enriched = self._enrich_post(post_raw, username=username, followers=followers)
                        enriched_posts.append(enriched)
                        logger.info(
                            "📄 post_enriched",
                            username=username,
                            index=i + 1,
                            total=post_count,
                            shortcode=enriched.get("shortcode", ""),
                        )
                        await self._random_delay(
                            self.settings.scrape_min_delay,
                            self.settings.scrape_max_delay,
                        )
                    except Exception as exc:
                        logger.warning(
                            "⚠️ post_enrich_failed",
                            username=username,
                            post_url=post_url,
                            error=str(exc),
                        )
                        continue

                sample_captions = [
                    p["caption"] for p in enriched_posts if p.get("caption")
                ][:10]

                profile_result = {
                    "username": username,
                    "full_name": profile_raw.get("full_name", ""),
                    "biography": profile_raw.get("biography", ""),
                    "followers": followers,
                    "following": profile_raw.get("following", 0),
                    "post_count": profile_raw.get("post_count", len(enriched_posts)),
                    "profile_pic_url": profile_raw.get("profile_pic_url"),
                    "is_private": profile_raw.get("is_private", False),
                    "is_business": profile_raw.get("is_business", False),
                    "is_verified": profile_raw.get("is_verified", False),
                    "external_url": profile_raw.get("external_url"),
                    "posts": enriched_posts,
                    "sample_captions": sample_captions,
                    "scraped_at": datetime.now(timezone.utc).isoformat(),
                    "success": True,
                }

                logger.info(
                    "✅ profile_extraction_completed",
                    username=username,
                    post_count=len(enriched_posts),
                    followers=followers,
                )
                return profile_result
        except Exception as exc:
            logger.error("❌ profile_scrape_failed", username=username, error=str(exc))
            return _empty_profile(username, reason=str(exc))

    async def discover_niche_brands(
        self,
        niche: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Discover Instagram brand accounts for a given niche via hashtag exploration.
        Returns a ranked list of brand dicts.
        """
        if not _PLAYWRIGHT_AVAILABLE or not self._ready:
            logger.warning("⚠️ playwright_unavailable_discover", niche=niche)
            return []

        logger.info("🔥 discovering_niche_brands", niche=niche, limit=limit)

        niche_lower = niche.lower().strip()
        hashtag_list = _NICHE_HASHTAGS.get(niche_lower, [
            niche_lower,
            f"{niche_lower}egypt",
            f"{niche_lower}brand",
            f"{niche_lower}fashion",
            f"egypt{niche_lower}",
        ])

        brand_scores: Dict[str, Dict[str, Any]] = {}

        # Hashtag URL fallback chain.  Instagram retired the
        # ``/explore/tags/{tag}/`` path for anonymous traffic in late 2023;
        # try the modern paths first, fall back to the legacy one.  We
        # accept the first URL that responds without redirecting to login.
        def _hashtag_urls(tag: str) -> List[str]:
            from urllib.parse import quote
            return [
                f"https://www.instagram.com/explore/tags/{tag}/",                           # legacy (may still work for some regions)
                f"https://www.instagram.com/explore/search/keyword/?q=%23{quote(tag)}",     # current explore-search path
                f"https://www.instagram.com/{tag}/",                                        # public-tag canonical
            ]

        try:
            async with self._acquired_context() as context:
                page = await self._new_page(context)

                for hashtag in hashtag_list[:4]:
                    posts: List[Dict[str, Any]] = []
                    nav_url_used: Optional[str] = None
                    for candidate_url in _hashtag_urls(hashtag):
                        logger.info("🏷️ exploring_hashtag_url", hashtag=hashtag, url=candidate_url)
                        nav_ok = await self._navigate_with_retry(page, candidate_url)
                        if not nav_ok:
                            continue
                        # If Instagram redirected us to the login wall the URL
                        # changes to /accounts/login/ — bail and try next URL.
                        try:
                            current_url = page.url
                        except Exception:
                            current_url = ""
                        if "/accounts/login" in current_url:
                            logger.info("↪︎ hashtag_url_login_redirect", url=candidate_url)
                            continue

                        await self._wait_for_content(page, "hashtag")
                        await self._human_scroll(page, steps=3, scroll_px=500)
                        posts = await self._extract_hashtag_posts(page, hashtag, limit=30)
                        if posts:
                            nav_url_used = candidate_url
                            break

                    if not posts:
                        logger.warning("⚠️ hashtag_no_posts_from_any_url", hashtag=hashtag)
                        continue

                    logger.info(
                        "✅ hashtag_extracted",
                        hashtag=hashtag,
                        url=nav_url_used,
                        post_count=len(posts),
                    )

                    for post in posts:
                        owner = post.get("owner")
                        if not owner:
                            continue
                        likes = int(post.get("likes", 0) or 0)
                        comments = int(post.get("comments_count", 0) or 0)
                        eng = likes + comments

                        if owner not in brand_scores:
                            brand_scores[owner] = {
                                "username": owner,
                                "total_engagement": 0,
                                "post_count": 0,
                                "hashtag_sources": [],
                                "avg_likes": 0.0,
                                "followers": 0,
                                "rank_score": 0.0,
                            }
                        brand_scores[owner]["total_engagement"] += eng
                        brand_scores[owner]["post_count"] += 1
                        if hashtag not in brand_scores[owner]["hashtag_sources"]:
                            brand_scores[owner]["hashtag_sources"].append(hashtag)

                    await self._random_delay(
                        self.settings.scrape_min_delay,
                        self.settings.scrape_max_delay,
                    )

                # Compute avg_likes and rank_score
                for username, info in brand_scores.items():
                    pcount = max(info["post_count"], 1)
                    info["avg_likes"] = round(info["total_engagement"] / pcount, 1)
                    # Rank score: blend of engagement × hashtag breadth
                    info["rank_score"] = round(
                        info["avg_likes"] * (1 + 0.2 * len(info["hashtag_sources"])), 2
                    )

                # Sort by rank_score
                ranked = sorted(
                    brand_scores.values(),
                    key=lambda x: x["rank_score"],
                    reverse=True,
                )

                # Lightweight follower check for top 15 candidates
                top_candidates = ranked[:15]
                logger.info("🔍 checking_top_candidates", count=len(top_candidates))
                for candidate in top_candidates[:limit]:
                    try:
                        cand_url = f"https://www.instagram.com/{candidate['username']}/"
                        nav_ok = await self._navigate_with_retry(page, cand_url)
                        if nav_ok:
                            followers_js = """
                            (function() {
                                var titleEl = document.querySelector('title');
                                if (!titleEl) return 0;
                                var m = titleEl.textContent.match(/([\\d,]+)\\s+Followers/i);
                                return m ? parseInt(m[1].replace(/,/g,''), 10) : 0;
                            })()
                            """
                            followers = await page.evaluate(followers_js)
                            candidate["followers"] = int(followers or 0)
                            # Re-weight rank_score with follower signal
                            if candidate["followers"] > 0:
                                candidate["rank_score"] = round(
                                    candidate["rank_score"] * (1 + min(candidate["followers"] / 100_000, 1.0)),
                                    2,
                                )
                            await self._random_delay(1.0, 2.5)
                    except Exception as exc:
                        logger.warning(
                            "⚠️ candidate_check_failed",
                            username=candidate["username"],
                            error=str(exc),
                        )

                # Final sort after follower enrichment
                top_candidates.sort(key=lambda x: x["rank_score"], reverse=True)
                result = top_candidates[:limit]

                logger.info("✅ niche_brands_discovered", niche=niche, count=len(result))
                return result
        except Exception as exc:
            logger.error("❌ discover_niche_brands_failed", niche=niche, error=str(exc))
            return []

    async def run_instagram_scraper(
        self,
        targets: List[str],
    ) -> List[Dict[str, Any]]:
        """
        Entrypoint for scraping a mixed list of URLs and/or usernames.

        Each target is classified as:
          - 'post'    → scrape_single_instagram_post
          - 'profile' → scrape_instagram_profile

        Returns a combined list of result dicts.
        """
        if not _PLAYWRIGHT_AVAILABLE or not self._ready:
            logger.warning("⚠️ playwright_unavailable_run_scraper", targets=targets)
            return [_empty_post(url=t, reason="playwright_unavailable") for t in targets]

        logger.info("🎯 run_instagram_scraper", target_count=len(targets))

        post_tasks: List[Tuple[int, str]] = []
        profile_tasks: List[Tuple[int, str]] = []

        for idx, target in enumerate(targets):
            id_type, value = self._normalize_identifier(target)
            if id_type == "post":
                post_tasks.append((idx, value))
            else:
                profile_tasks.append((idx, value))

        results: List[Optional[Dict[str, Any]]] = [None] * len(targets)

        # Run post scrapes concurrently
        if post_tasks:
            sem = asyncio.Semaphore(self.max_workers)

            async def _run_post(idx: int, url: str) -> Tuple[int, Dict[str, Any]]:
                async with sem:
                    try:
                        return idx, await self.scrape_single_instagram_post(url)
                    except Exception as exc:
                        return idx, _empty_post(url=url, reason=str(exc))

            post_results = await asyncio.gather(
                *[asyncio.create_task(_run_post(i, u)) for i, u in post_tasks],
                return_exceptions=False,
            )
            for idx, data in post_results:
                results[idx] = data

        # Run profile scrapes sequentially to avoid rate limits
        for idx, username in profile_tasks:
            try:
                result = await self.scrape_instagram_profile(username)
                results[idx] = result
            except Exception as exc:
                logger.warning("⚠️ run_scraper_profile_failed", username=username, error=str(exc))
                results[idx] = _empty_profile(username, reason=str(exc))

        final = [r for r in results if r is not None]
        logger.info("✅ run_instagram_scraper_done", total=len(targets), returned=len(final))
        return final
