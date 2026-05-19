"""Viral content detection and scoring."""

import re
from typing import Any, Dict, List

FASHION_BENCHMARK_ER = 2.0  # % — industry average engagement rate for fashion
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FFFF\U00002600-\U000027BF]")
CTA_WORDS = ["dm", "order", "link in bio", "shop", "click", "واتساب", "أوردر", "توصيل", "للطلب", "اطلب"]


class ViralDetector:
    def detect(self, posts: List[Dict[str, Any]], followers: int) -> Dict[str, Any]:
        if not posts or followers <= 0:
            return {"viral_score": 0.0, "viral_posts": [], "viral_patterns": {}}

        scored = []
        for post in posts:
            likes = post.get("likes", 0) or 0
            comments = post.get("comments_count", 0) or 0
            er = (likes + comments) / followers * 100
            scored.append({**post, "_er": round(er, 4)})

        scored.sort(key=lambda p: p["_er"], reverse=True)

        ers = [p["_er"] for p in scored]
        avg_er = sum(ers) / len(ers)
        top3_avg = sum(ers[:3]) / min(3, len(ers))

        viral_score = round(min(100.0, (top3_avg / FASHION_BENCHMARK_ER) * 50), 1)
        engagement_score = round(min(100.0, (avg_er / FASHION_BENCHMARK_ER) * 50), 1)

        viral_threshold = max(avg_er * 2.0, 1.0)
        viral_posts = [
            {
                "post_id": p.get("post_id"),
                "caption": (p.get("caption") or "")[:250],
                "likes": p.get("likes", 0),
                "comments_count": p.get("comments_count", 0),
                "engagement_rate": p["_er"],
                "timestamp": p.get("timestamp"),
                "image_url": p.get("image_url"),
                "is_video": p.get("is_video", False),
            }
            for p in scored[:5]
            if p["_er"] >= viral_threshold or p in scored[:3]
        ]

        top_captions = [p.get("caption") or "" for p in scored[:5]]
        patterns = self._analyze_patterns(top_captions)

        return {
            "viral_score": viral_score,
            "engagement_score": engagement_score,
            "avg_engagement_rate": round(avg_er, 4),
            "viral_posts": viral_posts[:5],
            "viral_patterns": patterns,
        }

    @staticmethod
    def _analyze_patterns(captions: List[str]) -> Dict[str, Any]:
        combined = " ".join(captions).lower()
        non_empty = [c for c in captions if c.strip()]
        return {
            "uses_emojis": bool(EMOJI_RE.search(combined)),
            "uses_arabic": bool(re.search(r"[؀-ۿ]", combined)),
            "uses_questions": "?" in combined,
            "uses_cta": any(w in combined for w in CTA_WORDS),
            "avg_caption_length": round(
                sum(len(c) for c in non_empty) / max(len(non_empty), 1)
            ),
        }
