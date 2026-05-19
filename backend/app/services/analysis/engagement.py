"""Engagement metrics: rate, frequency, posting patterns."""

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class EngagementAnalyzer:
    @staticmethod
    def compute_engagement_rate(likes: int, comments: int, followers: int) -> float:
        if followers <= 0:
            return 0.0
        return round((likes + comments) / followers * 100, 4)

    def analyze_brand(
        self, profile: Dict[str, Any], posts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        followers = profile.get("followers", 0) or 0

        if not posts:
            return {
                "username": profile.get("username"),
                "followers": followers,
                "total_posts_analyzed": 0,
                "avg_likes_per_post": 0,
                "avg_engagement_rate": 0,
                "posting_frequency_days": None,
                "best_posting_day": None,
                "best_posting_hour": None,
                "top_post": None,
            }

        likes_list = [p.get("likes", 0) or 0 for p in posts]
        comments_list = [p.get("comments_count", 0) or 0 for p in posts]

        total_likes = sum(likes_list)
        total_comments = sum(comments_list)
        avg_likes = total_likes / len(posts)
        eng_rates = [
            self.compute_engagement_rate(l, c, followers)
            for l, c in zip(likes_list, comments_list)
        ]
        avg_eng_rate = sum(eng_rates) / len(eng_rates) if eng_rates else 0.0

        best_day, best_hour = self._best_posting_time(posts)
        return {
            "username": profile.get("username"),
            "followers": followers,
            "total_posts_analyzed": len(posts),
            "total_likes": total_likes,
            "total_comments": total_comments,
            "avg_likes_per_post": round(avg_likes, 1),
            "avg_comments_per_post": round(total_comments / len(posts), 1),
            "avg_engagement_rate": round(avg_eng_rate, 4),
            "max_likes": max(likes_list) if likes_list else 0,
            "posting_frequency_days": self._posting_frequency(posts),
            "best_posting_day": best_day,
            "best_posting_hour": best_hour,
            "top_post": self._top_post(posts),
        }

    @staticmethod
    def _posting_frequency(posts: List[Dict[str, Any]]) -> Optional[float]:
        timestamps = []
        for p in posts:
            ts = p.get("timestamp") or p.get("posted_at")
            if not ts:
                continue
            try:
                if isinstance(ts, str):
                    timestamps.append(datetime.fromisoformat(ts.replace("Z", "+00:00")))
                elif isinstance(ts, datetime):
                    timestamps.append(ts)
            except (ValueError, TypeError):
                pass
        if len(timestamps) < 2:
            return None
        timestamps.sort(reverse=True)
        gaps = [
            (timestamps[i] - timestamps[i + 1]).total_seconds() / 86400
            for i in range(len(timestamps) - 1)
        ]
        return round(sum(gaps) / len(gaps), 2)

    @staticmethod
    def _best_posting_time(posts: List[Dict[str, Any]]) -> Tuple[Optional[str], Optional[str]]:
        by_day: Dict[int, List[int]] = {i: [] for i in range(7)}
        by_hour: Dict[int, List[int]] = {i: [] for i in range(24)}

        for p in posts:
            ts = p.get("timestamp") or p.get("posted_at")
            if not ts:
                continue
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00")) if isinstance(ts, str) else ts
                eng = (p.get("likes", 0) or 0) + (p.get("comments_count", 0) or 0)
                by_day[dt.weekday()].append(eng)
                by_hour[dt.hour].append(eng)
            except (ValueError, TypeError):
                continue

        if not any(by_day.values()):
            return None, None

        best_day = max(by_day, key=lambda d: sum(by_day[d]) / max(len(by_day[d]), 1))
        best_hour = max(by_hour, key=lambda h: sum(by_hour[h]) / max(len(by_hour[h]), 1))
        return DAYS[best_day], f"{best_hour:02d}:00"

    @staticmethod
    def _top_post(posts: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not posts:
            return None
        return max(
            posts,
            key=lambda p: (p.get("likes", 0) or 0) + (p.get("comments_count", 0) or 0),
        )
