"""
Instagram scraping via instaloader.

Wraps instaloader in async-friendly methods (heavy I/O runs in a thread pool).
Honours rate limits, retries with backoff, and uses the cache repository.
"""

import asyncio
import random
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

import instaloader

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.repositories.cache import CacheRepository

logger = get_logger("scraper")


class InstagramScraper:
    """Single class for both hashtag and brand-profile scraping."""

    def __init__(self, cache: Optional[CacheRepository] = None):
        self.settings = get_settings()
        self.cache = cache
        self.loader = instaloader.Instaloader(
            download_pictures=False,
            download_videos=False,
            download_video_thumbnails=False,
            download_geotags=False,
            download_comments=False,
            save_metadata=False,
            compress_json=False,
            quiet=True,
        )
        self._authenticated = False
        self._authenticate()

    def _authenticate(self) -> None:
        u, p = self.settings.instagram_username, self.settings.instagram_password
        if u and p:
            try:
                self.loader.login(u, p)
                self._authenticated = True
                logger.info("instagram_authenticated", username=u)
            except Exception as e:
                logger.warning("instagram_auth_failed", error=str(e))
        else:
            logger.info("instagram_anonymous_mode")

    def _delay(self) -> None:
        time.sleep(random.uniform(
            self.settings.scrape_min_delay,
            self.settings.scrape_max_delay,
        ))

    # ── Hashtag scraping ────────────────────────────────────────────────────

    def _scrape_hashtag_sync(self, hashtag: str, limit: int) -> List[Dict[str, Any]]:
        # No credentials → skip live Instagram entirely and use demo data.
        if not self._authenticated:
            from app.services.scraping.mock_data import get_mock_hashtag_posts
            posts = get_mock_hashtag_posts(hashtag, limit)
            logger.info("hashtag_demo_fallback", hashtag=hashtag, count=len(posts))
            return posts

        posts: List[Dict[str, Any]] = []
        for attempt in range(1, 4):
            try:
                hashtag_obj = instaloader.Hashtag.from_name(self.loader.context, hashtag)
                for post in hashtag_obj.get_posts():
                    if len(posts) >= limit:
                        break
                    try:
                        posts.append({
                            "post_id": post.shortcode,
                            "username": post.owner_username,
                            "caption": post.caption or "",
                            "likes": post.likes,
                            "comments_count": post.comments,
                            "image_url": post.url,
                            "timestamp": post.date_utc.isoformat(),
                            "hashtag_source": hashtag,
                        })
                        self._delay()
                    except Exception as inner:
                        logger.warning("post_extract_failed", hashtag=hashtag, error=str(inner))
                break
            except instaloader.exceptions.ConnectionException as e:
                wait = 2 ** attempt
                logger.warning("hashtag_retry", hashtag=hashtag, attempt=attempt, wait=wait, error=str(e))
                time.sleep(wait)
            except Exception as e:
                logger.error("hashtag_unrecoverable", hashtag=hashtag, error=str(e))
                break

        logger.info("hashtag_scraped", hashtag=hashtag, count=len(posts))
        return posts

    async def scrape_hashtag(self, hashtag: str, limit: int) -> List[Dict[str, Any]]:
        """Scrape a single hashtag with caching."""
        cache_key = f"hashtag:{hashtag}:{limit}"
        if self.cache:
            cached = await self.cache.get(cache_key)
            if cached:
                logger.info("hashtag_cache_hit", hashtag=hashtag, count=len(cached))
                return cached

        posts = await asyncio.to_thread(self._scrape_hashtag_sync, hashtag, limit)

        if self.cache and posts:
            await self.cache.set(cache_key, posts, self.settings.cache_ttl_hours)
        return posts

    async def scrape_hashtags(
        self,
        hashtags: List[str],
        limit_per_hashtag: int,
        on_progress: Optional[Callable[[int, int], None]] = None,
    ) -> List[Dict[str, Any]]:
        """Scrape multiple hashtags, deduplicating by post_id."""
        all_posts: Dict[str, Dict] = {}
        for i, tag in enumerate(hashtags, 1):
            posts = await self.scrape_hashtag(tag, limit_per_hashtag)
            for p in posts:
                all_posts[p["post_id"]] = p
            if on_progress:
                on_progress(i, len(hashtags))
        logger.info("hashtags_complete", total=len(all_posts), source_count=len(hashtags))
        return list(all_posts.values())

    # ── Profile scraping ────────────────────────────────────────────────────

    def _scrape_profile_sync(
        self, username: str, post_limit: int, include_comments: bool
    ) -> Optional[Dict[str, Any]]:
        try:
            profile = instaloader.Profile.from_username(self.loader.context, username)
        except Exception as e:
            logger.error("profile_load_failed", username=username, error=str(e))
            return None

        posts, captions = [], []
        try:
            for post in profile.get_posts():
                if len(posts) >= post_limit:
                    break
                comments = []
                if include_comments and self._authenticated:
                    try:
                        for c in post.get_comments():
                            comments.append({
                                "commenter": c.owner.username,
                                "text": c.text,
                                "commented_at": c.created_at_utc.isoformat(),
                            })
                            if len(comments) >= 30:
                                break
                    except Exception:
                        pass

                posts.append({
                    "post_id": post.shortcode,
                    "username": profile.username,
                    "caption": post.caption or "",
                    "likes": post.likes,
                    "comments_count": post.comments,
                    "image_url": post.url,
                    "timestamp": post.date_utc.isoformat(),
                    "is_video": post.is_video,
                    "location": post.location.name if post.location else None,
                    "comments": comments,
                })
                if post.caption:
                    captions.append(post.caption[:500])
                self._delay()
        except Exception as e:
            logger.error("profile_post_iteration_failed", username=username, error=str(e))

        return {
            "username": username,
            "full_name": profile.full_name,
            "biography": profile.biography or "",
            "followers": profile.followers,
            "following": profile.followees,
            "post_count": profile.mediacount,
            "profile_pic_url": profile.profile_pic_url,
            "is_private": profile.is_private,
            "is_business": profile.is_business_account,
            "sample_captions": captions[:10],
            "posts": posts,
            "scraped_at": datetime.utcnow().isoformat(),
        }

    async def scrape_profile(
        self, username: str, post_limit: int, include_comments: bool = True
    ) -> Optional[Dict[str, Any]]:
        cache_key = f"profile:{username}:{post_limit}"
        if self.cache:
            cached = await self.cache.get(cache_key)
            if cached:
                logger.info("profile_cache_hit", username=username)
                return cached

        # No credentials → skip live Instagram entirely and use demo data.
        if not self._authenticated:
            from app.services.scraping.mock_data import get_mock_profile
            result = get_mock_profile(username)
            logger.info("profile_demo_fallback", username=username)
        else:
            result = await asyncio.to_thread(
                self._scrape_profile_sync, username, post_limit, include_comments
            )

        if result and self.cache:
            await self.cache.set(cache_key, result, self.settings.cache_ttl_hours)
        return result
