"""
App-level Playwright browser pool.

One Chromium instance is launched at FastAPI startup and lives for the
process lifetime.  Each scraping request obtains a fresh
``BrowserContext`` (cheap, ~50ms) from the shared browser via
``acquire_context()``, then releases it when the ``async with`` block
exits.

Why a pool
----------
Without this, every scrape would launch its own Chromium (~1-3s +
~150MB).  Under any real load that exhausts memory on Railway.  With the
pool we share a single ~180MB Chromium across thousands of contexts.

Auth persistence
----------------
If the env var ``INSTAGRAM_STORAGE_STATE_PATH`` points to an existing
JSON file (produced by ``playwright codegen`` after a manual login), the
pool will inject ``storage_state=...`` into every new context — Instagram
sees the contexts as authenticated and serves real data instead of the
login wall.  Absent the file, contexts run anonymous and rely on the
OG-meta extraction fallback.

Concurrency
-----------
``max_concurrent_contexts`` caps how many contexts can exist at once
across the entire app.  Tune via env var ``BROWSER_POOL_MAX_CONTEXTS``
(default 12 — comfortable on a 512MB Railway instance).

Lifecycle
---------
``await browser_pool.start()`` in lifespan startup.
``await browser_pool.stop()`` in lifespan shutdown.
``browser_pool.is_ready`` → bool, callers can check.
"""

from __future__ import annotations

import asyncio
import json
import os
import random
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Optional

from app.core.logging import get_logger

logger = get_logger("browser_pool")

# Same UA list shape as playwright_scraper — keep them in sync so the pool
# can serve contexts with realistic fingerprints.
_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
]


class BrowserPool:
    """
    Singleton-style app-level browser pool.  Do not instantiate directly;
    use the module-level ``browser_pool`` instance and the lifespan hooks.
    """

    def __init__(
        self,
        *,
        max_concurrent_contexts: int = 12,
        headless: bool = True,
    ) -> None:
        self.max_concurrent_contexts = max_concurrent_contexts
        self.headless = headless
        self._semaphore: asyncio.Semaphore = asyncio.Semaphore(max_concurrent_contexts)
        self._playwright: Any = None
        self._browser: Any = None
        self._storage_state: Optional[dict] = None
        self._lock = asyncio.Lock()
        self._ready = False

    # ── Public API ────────────────────────────────────────────────────────

    @property
    def is_ready(self) -> bool:
        return self._ready and self._browser is not None

    async def start(self) -> None:
        """Launch Chromium once.  Idempotent.  Called from FastAPI lifespan."""
        async with self._lock:
            if self._ready:
                return

            # Import lazily so apps that don't use scraping never pay the
            # cost of resolving the playwright module at import time.
            try:
                from playwright.async_api import async_playwright
            except ImportError:
                logger.warning("⚠️ browser_pool_playwright_unavailable",
                               detail="playwright not installed — pool stays inactive")
                return

            try:
                self._playwright = await async_playwright().start()
                self._browser = await self._playwright.chromium.launch(
                    headless=self.headless,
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

                # Optional auth state — if the file exists, every new context
                # will be created as authenticated.
                self._load_storage_state()

                self._ready = True
                logger.info(
                    "🚀 browser_pool_ready",
                    max_concurrent_contexts=self.max_concurrent_contexts,
                    authenticated=self._storage_state is not None,
                )
            except Exception as exc:
                logger.error("❌ browser_pool_start_failed", error=str(exc))
                self._ready = False

    async def stop(self) -> None:
        """Close browser + playwright.  Called from FastAPI lifespan shutdown."""
        async with self._lock:
            try:
                if self._browser:
                    await self._browser.close()
            except Exception as exc:
                logger.warning("⚠️ browser_pool_browser_close_error", error=str(exc))
            try:
                if self._playwright:
                    await self._playwright.stop()
            except Exception as exc:
                logger.warning("⚠️ browser_pool_playwright_stop_error", error=str(exc))
            self._browser = None
            self._playwright = None
            self._ready = False
            logger.info("🛑 browser_pool_stopped")

    @asynccontextmanager
    async def acquire_context(
        self,
        *,
        locale: str = "en-US",
        timezone_id: str = "America/New_York",
    ) -> AsyncIterator[Any]:
        """
        Async context manager.  Acquires the pool semaphore, yields a fresh
        ``BrowserContext`` (with randomised viewport and UA), and closes the
        context on exit.  Raises ``RuntimeError`` if the pool isn't ready.

        Usage::

            async with browser_pool.acquire_context() as context:
                page = await context.new_page()
                ...
        """
        if not self.is_ready:
            raise RuntimeError("browser_pool_not_ready — call start() first")

        async with self._semaphore:
            viewport = random.choice([
                {"width": 1366, "height": 768},
                {"width": 1920, "height": 1080},
            ])
            ctx_kwargs: dict = {
                "viewport":           viewport,
                "user_agent":         random.choice(_USER_AGENTS),
                "locale":             locale,
                "timezone_id":        timezone_id,
                "java_script_enabled": True,
                "bypass_csp":         True,
                "extra_http_headers": {
                    "Accept-Language": "en-US,en;q=0.9",
                    "Accept-Encoding": "gzip, deflate, br",
                    "DNT": "1",
                    "Sec-Fetch-Mode": "navigate",
                },
            }
            if self._storage_state is not None:
                ctx_kwargs["storage_state"] = self._storage_state

            context = await self._browser.new_context(**ctx_kwargs)
            try:
                yield context
            finally:
                try:
                    await context.close()
                except Exception as exc:
                    logger.warning("⚠️ browser_pool_context_close_error", error=str(exc))

    # ── Internal ──────────────────────────────────────────────────────────

    def _load_storage_state(self) -> None:
        """
        If ``INSTAGRAM_STORAGE_STATE_PATH`` points to a readable JSON file,
        load it into memory so every new context starts authenticated.

        Generate the file once locally::

            playwright codegen instagram.com
            # log in manually, then save:  --save-storage=storage.json

        Then deploy with ``INSTAGRAM_STORAGE_STATE_PATH=/data/storage.json``.
        """
        path_str = os.environ.get("INSTAGRAM_STORAGE_STATE_PATH", "").strip()
        if not path_str:
            return

        path = Path(path_str)
        if not path.is_file():
            logger.warning("⚠️ browser_pool_storage_state_missing", path=path_str)
            return

        try:
            self._storage_state = json.loads(path.read_text(encoding="utf-8"))
            logger.info("🔐 browser_pool_storage_state_loaded", path=path_str)
        except Exception as exc:
            logger.warning(
                "⚠️ browser_pool_storage_state_invalid",
                path=path_str,
                error=str(exc),
            )
            self._storage_state = None


# ---------------------------------------------------------------------------
# Module-level singleton.  Import this and call start()/stop() from lifespan.
# ---------------------------------------------------------------------------

_pool_max = int(os.environ.get("BROWSER_POOL_MAX_CONTEXTS", "12"))
browser_pool = BrowserPool(max_concurrent_contexts=_pool_max)
