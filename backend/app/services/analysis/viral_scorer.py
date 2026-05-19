"""
Viral Scoring Engine v2.

Produces 6 normalized scores (0-100) for each post and brand:
  - viral_score          : top-3 ER vs fashion benchmark
  - engagement_score     : likes + comments quality-weighted
  - trend_influence      : recency-weighted growth acceleration
  - audience_resonance   : comment quality ratio (meaningful vs emoji-only)
  - brand_momentum       : follower growth proxy + posting consistency
  - market_visibility    : reach estimation from hashtag distribution
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger

logger = get_logger("viral_scorer")

# Egyptian fashion benchmark engagement rate (%)
FASHION_BENCHMARK_ER = 2.5
# Recency decay: posts older than this many days get diminishing weight
RECENCY_HALF_LIFE_DAYS = 14
# Minimum followers to compute meaningful ER
MIN_FOLLOWERS = 100

EMOJI_RE_CHARS = set("❤️😍🔥💯👏✨💎🌹😻💕🎉🌟⭐💪🙌👌😂🥰😊")


class ViralScorer:
    """Compute per-post and per-brand viral intelligence scores."""

    def __init__(self, benchmark_er: float = FASHION_BENCHMARK_ER):
        self.benchmark_er = benchmark_er

    # ── Per-post scores ────────────────────────────────────────────────────

    def post_viral_score(
        self,
        likes: int,
        comments: int,
        followers: int,
        *,
        views: int = 0,
        posted_at: Optional[datetime] = None,
    ) -> float:
        """0-100. Uses engagement-rate vs benchmark; boosted by recency and views."""
        if followers < MIN_FOLLOWERS:
            return 0.0
        er = (likes + comments) / followers * 100
        base = min(100.0, (er / self.benchmark_er) * 50)

        # View boost (if Reels views available)
        if views and likes:
            view_to_like = views / max(likes, 1)
            if view_to_like > 20:
                base = min(100.0, base * 1.15)

        # Recency boost
        if posted_at:
            age_days = self._age_days(posted_at)
            decay = math.exp(-0.693 * age_days / RECENCY_HALF_LIFE_DAYS)
            base = base * (0.7 + 0.3 * decay)

        return round(base, 2)

    @staticmethod
    def post_engagement_score(
        likes: int,
        comments: int,
        followers: int,
        *,
        comment_quality: float = 0.5,
    ) -> float:
        """0-100. Rewards meaningful comments over raw counts."""
        if followers < MIN_FOLLOWERS:
            return 0.0
        raw_er = (likes + comments) / followers * 100
        quality_weighted = likes / max(followers, 1) * 100 + (
            comments / max(followers, 1) * 100 * (1 + comment_quality)
        )
        score = min(100.0, (quality_weighted / (FASHION_BENCHMARK_ER * 1.5)) * 50)
        return round(score, 2)

    @staticmethod
    def comment_quality_ratio(comments: List[str]) -> float:
        """0-1. Ratio of meaningful comments (>5 chars, not emoji-only)."""
        if not comments:
            return 0.5
        meaningful = sum(
            1 for c in comments
            if len(c.strip()) > 5
            and not all(ch in EMOJI_RE_CHARS or ch in " " for ch in c.strip())
        )
        return round(meaningful / len(comments), 3)

    # ── Per-brand scores ───────────────────────────────────────────────────

    def brand_viral_score(self, posts: List[Dict[str, Any]], followers: int) -> float:
        """Average of top-3 post viral scores."""
        if not posts:
            return 0.0
        scores = sorted(
            [
                self.post_viral_score(
                    p.get("likes", 0) or 0,
                    p.get("comments_count", 0) or 0,
                    followers,
                    posted_at=self._parse_ts(p.get("timestamp") or p.get("posted_at")),
                )
                for p in posts
            ],
            reverse=True,
        )
        top3 = scores[:3]
        return round(sum(top3) / len(top3), 2)

    def brand_trend_influence(
        self,
        posts: List[Dict[str, Any]],
        followers: int,
        *,
        window_days: int = 30,
    ) -> float:
        """0-100. Engagement acceleration over last N days vs prior N days."""
        if not posts or followers < MIN_FOLLOWERS:
            return 0.0
        now = datetime.now(timezone.utc)
        recent, prior = [], []
        for p in posts:
            ts = self._parse_ts(p.get("timestamp") or p.get("posted_at"))
            if ts is None:
                continue
            age = self._age_days(ts)
            er = ((p.get("likes", 0) or 0) + (p.get("comments_count", 0) or 0)) / followers * 100
            if age <= window_days:
                recent.append(er)
            elif age <= window_days * 2:
                prior.append(er)
        avg_recent = sum(recent) / max(len(recent), 1)
        avg_prior = sum(prior) / max(len(prior), 1) or self.benchmark_er
        ratio = avg_recent / avg_prior
        return round(min(100.0, ratio * 50), 2)

    def brand_audience_resonance(self, posts: List[Dict[str, Any]]) -> float:
        """0-100. Comment quality across all posts."""
        all_comments: List[str] = []
        for p in posts:
            for c in p.get("comments", []) or []:
                txt = c.get("text") if isinstance(c, dict) else str(c)
                if txt:
                    all_comments.append(txt)
        if not all_comments:
            return 50.0
        quality = self.comment_quality_ratio(all_comments)
        return round(quality * 100, 2)

    @staticmethod
    def brand_momentum(
        followers: int,
        post_count: int,
        avg_likes_per_post: float,
        posting_frequency_days: Optional[float],
    ) -> float:
        """0-100. Proxy for growth momentum from available static signals."""
        if followers < MIN_FOLLOWERS:
            return 0.0
        likes_per_follower = avg_likes_per_post / max(followers, 1)
        likes_score = min(50.0, likes_per_follower * 5000)
        consistency = 0.0
        if posting_frequency_days is not None and posting_frequency_days > 0:
            # Score highest at 1-day frequency, decays beyond 7 days
            consistency = min(50.0, 50.0 * math.exp(-0.1 * (posting_frequency_days - 1)))
        return round(likes_score + consistency, 2)

    @staticmethod
    def brand_market_visibility(
        followers: int,
        post_count: int,
        hashtag_reach: int = 0,
    ) -> float:
        """0-100. Follower-size + activity proxy for market visibility."""
        follower_score = min(60.0, math.log10(max(followers, 10)) / math.log10(1_000_000) * 60)
        activity_score = min(40.0, math.log10(max(post_count, 1) + 1) * 10)
        return round(follower_score + activity_score, 2)

    def score_post(
        self,
        post: Dict[str, Any],
        followers: int,
        *,
        comment_texts: Optional[List[str]] = None,
    ) -> Dict[str, float]:
        """Return all post-level scores as a dict."""
        likes = post.get("likes", 0) or 0
        comments = post.get("comments_count", 0) or 0
        views = post.get("views", 0) or 0
        ts = self._parse_ts(post.get("timestamp") or post.get("posted_at"))
        cq = self.comment_quality_ratio(comment_texts or [])
        return {
            "viral_score": self.post_viral_score(likes, comments, followers, views=views, posted_at=ts),
            "engagement_score": self.post_engagement_score(likes, comments, followers, comment_quality=cq),
            "engagement_rate": round((likes + comments) / max(followers, 1) * 100, 4),
        }

    def score_brand(
        self,
        profile: Dict[str, Any],
        posts: List[Dict[str, Any]],
    ) -> Dict[str, float]:
        """Return all brand-level scores as a dict."""
        followers = profile.get("followers", 0) or 0
        avg_likes = (
            sum(p.get("likes", 0) or 0 for p in posts) / max(len(posts), 1)
        )
        freq = self._compute_frequency(posts)
        return {
            "viral_score": self.brand_viral_score(posts, followers),
            "trend_influence": self.brand_trend_influence(posts, followers),
            "audience_resonance": self.brand_audience_resonance(posts),
            "brand_momentum": self.brand_momentum(
                followers,
                profile.get("post_count", 0) or 0,
                avg_likes,
                freq,
            ),
            "market_visibility": self.brand_market_visibility(
                followers,
                profile.get("post_count", 0) or 0,
            ),
        }

    # ── Helpers ────────────────────────────────────────────────────────────

    @staticmethod
    def _parse_ts(value: Any) -> Optional[datetime]:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        try:
            return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _age_days(ts: datetime) -> float:
        now = datetime.now(timezone.utc)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return max(0.0, (now - ts).total_seconds() / 86400)

    @staticmethod
    def _compute_frequency(posts: List[Dict[str, Any]]) -> Optional[float]:
        timestamps = []
        for p in posts:
            ts_raw = p.get("timestamp") or p.get("posted_at")
            if not ts_raw:
                continue
            try:
                ts = datetime.fromisoformat(str(ts_raw).replace("Z", "+00:00"))
                timestamps.append(ts)
            except (ValueError, TypeError):
                continue
        if len(timestamps) < 2:
            return None
        timestamps.sort(reverse=True)
        gaps = [(timestamps[i] - timestamps[i + 1]).total_seconds() / 86400 for i in range(len(timestamps) - 1)]
        return round(sum(gaps) / len(gaps), 2)
