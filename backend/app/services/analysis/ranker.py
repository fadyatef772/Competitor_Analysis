"""
Brand ranking: aggregates hashtag posts and scores brands.

Formula: score = (engagement_weight * normalized_engagement)
              + (frequency_weight * normalized_frequency)
"""

from collections import defaultdict
from typing import Any, Dict, List, Tuple

from app.core.logging import get_logger

logger = get_logger("ranker")


class BrandRanker:
    def __init__(
        self,
        top_n: int = 10,
        engagement_weight: float = 0.6,
        frequency_weight: float = 0.4,
    ):
        self.top_n = top_n
        self.engagement_weight = engagement_weight
        self.frequency_weight = frequency_weight

    def aggregate(self, posts: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        brands: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "frequency": 0,
            "total_likes": 0,
            "total_comments": 0,
            "total_engagement": 0,
            "posts": [],
        })

        for post in posts:
            username = post.get("username")
            if not username:
                continue
            b = brands[username]
            b["frequency"] += 1
            b["total_likes"] += post.get("likes", 0) or 0
            b["total_comments"] += post.get("comments_count", 0) or 0
            b["total_engagement"] += (post.get("likes", 0) or 0) + (post.get("comments_count", 0) or 0)
            b["posts"].append(post)

        logger.info("brands_aggregated", post_count=len(posts), brand_count=len(brands))
        return dict(brands)

    @staticmethod
    def _normalize(values: List[float]) -> List[float]:
        if not values:
            return []
        mn, mx = min(values), max(values)
        if mx == mn:
            return [1.0] * len(values)
        return [(v - mn) / (mx - mn) for v in values]

    def score_and_rank(
        self, aggregated: Dict[str, Dict[str, Any]]
    ) -> List[Tuple[str, float, Dict]]:
        usernames = list(aggregated.keys())
        if not usernames:
            return []

        engagements = [aggregated[u]["total_engagement"] for u in usernames]
        frequencies = [aggregated[u]["frequency"] for u in usernames]

        norm_eng = self._normalize(engagements)
        norm_freq = self._normalize(frequencies)

        ranked = []
        for i, username in enumerate(usernames):
            score = (
                self.engagement_weight * norm_eng[i]
                + self.frequency_weight * norm_freq[i]
            ) * 100
            metrics = aggregated[username].copy()
            metrics["score"] = round(score, 2)
            ranked.append((username, round(score, 2), metrics))

        ranked.sort(key=lambda x: x[1], reverse=True)
        return ranked

    def get_top_brands(self, posts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        aggregated = self.aggregate(posts)
        ranked = self.score_and_rank(aggregated)
        top = ranked[: self.top_n]

        result = []
        for username, score, metrics in top:
            result.append({
                "username": username,
                "score": score,
                "frequency": metrics["frequency"],
                "total_likes": metrics["total_likes"],
                "total_comments": metrics["total_comments"],
                "total_engagement": metrics["total_engagement"],
                "sample_posts": metrics["posts"][:5],
            })

        logger.info("brands_ranked", top_n=len(result))
        return result
