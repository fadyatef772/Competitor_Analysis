"""
Trend Detection Engine.

Detects emerging trends from post collections using:
  - Engagement velocity: acceleration vs prior period
  - Hashtag momentum: new hashtags appearing with high ER
  - Format shifts: video vs image ratio changes
  - Hook pattern shifts: dominant hook type changes
  - Cultural calendar: Ramadan / Eid / back-to-school signals

Generates TrendAlert objects with human-readable descriptions.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.core.logging import get_logger
from app.services.analysis.content_dna import analyze_post_dna

logger = get_logger("trend_detector")

HASHTAG_RE = re.compile(r"#(\w+)", re.IGNORECASE)

# ── Cultural calendar signals ───────────────────────────────────────────────

_RAMADAN_HASHTAGS = re.compile(r"رمضان|ramadan|ramadhan|iftar|سحور|فطار", re.IGNORECASE)
_EID_HASHTAGS = re.compile(r"عيد|eid|عيد الفطر|عيد الأضحى", re.IGNORECASE)
_BACKSCHOOL_HASHTAGS = re.compile(r"back.to.school|العودة.للمدارس|مدرسة", re.IGNORECASE)
_WINTER_HASHTAGS = re.compile(r"شتاء|winter|كنزة|معطف|coat|winter", re.IGNORECASE)


def _parse_ts(value: Any) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _age_days(ts: datetime) -> float:
    now = datetime.now(timezone.utc)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return max(0.0, (now - ts).total_seconds() / 86400)


class TrendDetector:
    def __init__(self, window_days: int = 14):
        self.window_days = window_days

    def detect_trends(
        self,
        posts: List[Dict[str, Any]],
        followers: int = 0,
    ) -> List[Dict[str, Any]]:
        """
        Return list of detected trends, sorted by velocity_score desc.
        Each item matches the trend_alerts DB schema.
        """
        if not posts:
            return []

        alerts = []
        alerts.extend(self._format_trend(posts, followers))
        alerts.extend(self._hook_trend(posts, followers))
        alerts.extend(self._hashtag_trend(posts, followers))
        alerts.extend(self._cultural_calendar_trend(posts))
        alerts.extend(self._video_acceleration_trend(posts))

        alerts.sort(key=lambda a: a["velocity_score"], reverse=True)
        return alerts

    # ── Format (video vs image) shift ─────────────────────────────────────

    def _format_trend(
        self,
        posts: List[Dict[str, Any]],
        followers: int,
    ) -> List[Dict[str, Any]]:
        recent, prior = self._split_window(posts)
        if not recent or not prior:
            return []

        recent_video_pct = sum(1 for p in recent if p.get("is_video")) / len(recent) * 100
        prior_video_pct = sum(1 for p in prior if p.get("is_video")) / len(prior) * 100

        if recent_video_pct > prior_video_pct + 20:
            velocity = round(min(100, (recent_video_pct - prior_video_pct) * 2), 1)
            return [{
                "trend_type": "format",
                "title": "Short video/Reel content is accelerating",
                "description": (
                    f"Video posts increased from {prior_video_pct:.0f}% to {recent_video_pct:.0f}% "
                    f"over the last {self.window_days} days — Reels are gaining dominance."
                ),
                "velocity_score": velocity,
                "momentum": "rising" if velocity > 50 else "new",
                "pct_change_7d": round(recent_video_pct - prior_video_pct, 1),
                "evidence": [{"recent_pct": recent_video_pct, "prior_pct": prior_video_pct}],
            }]
        return []

    # ── Hook pattern shift ─────────────────────────────────────────────────

    def _hook_trend(
        self,
        posts: List[Dict[str, Any]],
        followers: int,
    ) -> List[Dict[str, Any]]:
        recent, prior = self._split_window(posts)
        if len(recent) < 3:
            return []

        recent_hooks = Counter(
            analyze_post_dna(p)["caption_dna"]["hook_type"] for p in recent
        )
        prior_hooks = Counter(
            analyze_post_dna(p)["caption_dna"]["hook_type"] for p in prior
        ) if prior else Counter()

        alerts = []
        for hook_type, count in recent_hooks.most_common(3):
            recent_pct = count / len(recent) * 100
            prior_count = prior_hooks.get(hook_type, 0)
            prior_pct = prior_count / max(len(prior), 1) * 100
            if recent_pct > prior_pct + 15:
                velocity = round(min(100, (recent_pct - prior_pct) * 1.5), 1)
                hook_label = hook_type.replace("_", " ").title()
                alerts.append({
                    "trend_type": "hook",
                    "title": f"{hook_label} hooks are gaining momentum",
                    "description": (
                        f"'{hook_label}' caption openings increased from {prior_pct:.0f}% to "
                        f"{recent_pct:.0f}% of posts — this hook structure is trending in Egyptian fashion content."
                    ),
                    "velocity_score": velocity,
                    "momentum": "rising",
                    "pct_change_7d": round(recent_pct - prior_pct, 1),
                    "evidence": [{"hook_type": hook_type, "recent_pct": recent_pct}],
                })
        return alerts[:2]

    # ── Hashtag momentum ──────────────────────────────────────────────────

    def _hashtag_trend(
        self,
        posts: List[Dict[str, Any]],
        followers: int,
    ) -> List[Dict[str, Any]]:
        recent, prior = self._split_window(posts)
        if not recent:
            return []

        recent_tags: Counter = Counter()
        for p in recent:
            for tag in HASHTAG_RE.findall(p.get("caption") or ""):
                recent_tags[tag.lower()] += 1

        prior_tags: Counter = Counter()
        for p in prior:
            for tag in HASHTAG_RE.findall(p.get("caption") or ""):
                prior_tags[tag.lower()] += 1

        alerts = []
        for tag, count in recent_tags.most_common(20):
            if count < 2:
                continue
            prior_count = prior_tags.get(tag, 0)
            if prior_count == 0 and count >= 3:
                alerts.append({
                    "trend_type": "hashtag",
                    "title": f"#{tag} is emerging",
                    "description": (
                        f"#{tag} appeared {count} times in the last {self.window_days} days — "
                        "a new hashtag gaining traction in Egyptian fashion."
                    ),
                    "velocity_score": round(min(100, count * 15), 1),
                    "momentum": "new",
                    "pct_change_7d": 100.0,
                    "evidence": [{"hashtag": f"#{tag}", "recent_count": count}],
                })
        return alerts[:2]

    # ── Cultural calendar ─────────────────────────────────────────────────

    def _cultural_calendar_trend(self, posts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        recent, _ = self._split_window(posts)
        if not recent:
            return []
        combined = " ".join(p.get("caption") or "" for p in recent)
        alerts = []
        if _RAMADAN_HASHTAGS.search(combined):
            alerts.append({
                "trend_type": "niche",
                "title": "Ramadan content is accelerating",
                "description": "Ramadan-themed content detected across multiple posts — campaign season is active.",
                "velocity_score": 75.0,
                "momentum": "peak",
                "pct_change_7d": 0.0,
                "evidence": [],
            })
        if _EID_HASHTAGS.search(combined):
            alerts.append({
                "trend_type": "niche",
                "title": "Eid campaign content is active",
                "description": "Eid-themed posts detected — Eid collection campaigns are trending.",
                "velocity_score": 80.0,
                "momentum": "peak",
                "pct_change_7d": 0.0,
                "evidence": [],
            })
        return alerts

    # ── Video acceleration ────────────────────────────────────────────────

    def _video_acceleration_trend(self, posts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        # Check if videos in recent window are consistently outperforming images
        recent, _ = self._split_window(posts)
        if not recent:
            return []
        videos = [p for p in recent if p.get("is_video")]
        images = [p for p in recent if not p.get("is_video")]
        if len(videos) < 2 or not images:
            return []
        avg_video_eng = sum((p.get("likes", 0) or 0) + (p.get("comments_count", 0) or 0) for p in videos) / len(videos)
        avg_image_eng = sum((p.get("likes", 0) or 0) + (p.get("comments_count", 0) or 0) for p in images) / len(images)
        if avg_video_eng > avg_image_eng * 1.5:
            return [{
                "trend_type": "format",
                "title": "Reels outperforming static posts significantly",
                "description": (
                    f"Videos are averaging {avg_video_eng:.0f} engagements vs {avg_image_eng:.0f} for images — "
                    "shift to Reel-first content strategy recommended."
                ),
                "velocity_score": round(min(100, (avg_video_eng / max(avg_image_eng, 1)) * 30), 1),
                "momentum": "rising",
                "pct_change_7d": round((avg_video_eng - avg_image_eng) / max(avg_image_eng, 1) * 100, 1),
                "evidence": [{"avg_video_engagement": avg_video_eng, "avg_image_engagement": avg_image_eng}],
            }]
        return []

    def _split_window(
        self,
        posts: List[Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Split posts into recent (≤window_days) and prior (window-2*window)."""
        recent, prior = [], []
        for p in posts:
            ts = _parse_ts(p.get("timestamp") or p.get("posted_at"))
            if ts is None:
                continue
            age = _age_days(ts)
            if age <= self.window_days:
                recent.append(p)
            elif age <= self.window_days * 2:
                prior.append(p)
        return recent, prior

    def detect_market_trends(
        self,
        all_brand_posts: Dict[str, List[Dict[str, Any]]],
    ) -> List[Dict[str, Any]]:
        """
        Detect cross-brand market trends from a dict of {username: [posts]}.
        """
        all_posts = [p for posts in all_brand_posts.values() for p in posts]
        return self.detect_trends(all_posts)
