"""Rule-based brand insights + optional AI summary."""

from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.services.llm_client import LLMClient

logger = get_logger("insights")


class InsightsGenerator:
    def __init__(self):
        self._llm = LLMClient()
        self.use_ai = self._llm.available

    def _strengths(self, brand: Dict, engagement: Dict, sentiment: Dict) -> List[str]:
        s = []
        eng_rate = engagement.get("avg_engagement_rate", 0)
        if eng_rate > 3.0:
            s.append(f"Exceptional engagement rate of {eng_rate:.1f}% (industry avg ~1–3%)")
        elif eng_rate > 1.0:
            s.append(f"Solid engagement rate of {eng_rate:.1f}%")

        pos = sentiment.get("positive_pct", 0)
        if pos > 70:
            s.append(f"Highly positive community — {pos:.0f}% positive comments")
        elif pos > 50:
            s.append(f"Positive audience sentiment ({pos:.0f}% positive)")

        freq = engagement.get("posting_frequency_days")
        if freq is not None and freq < 2:
            s.append(f"Very active posting cadence (every {freq:.1f} days)")

        avg = engagement.get("avg_likes_per_post", 0)
        if avg > 1000:
            s.append(f"High avg likes per post ({int(avg):,})")

        return s or ["Consistent presence in Egypt fashion community"]

    def _weaknesses(self, engagement: Dict, sentiment: Dict) -> List[str]:
        w = []
        eng_rate = engagement.get("avg_engagement_rate", 0)
        if eng_rate < 0.5:
            w.append(f"Low engagement rate ({eng_rate:.2f}%) — audience may be disengaged")
        neg = sentiment.get("negative_pct", 0)
        if neg > 20:
            w.append(f"Elevated negative sentiment ({neg:.0f}%) — watch for complaints")
        freq = engagement.get("posting_frequency_days")
        if freq is not None and freq > 5:
            w.append(f"Infrequent posting (every {freq:.1f} days) limits reach")
        return w or ["No major weaknesses identified from available data"]

    def _opportunities(self, engagement: Dict) -> List[str]:
        ops = []
        best_day = engagement.get("best_posting_day")
        best_hour = engagement.get("best_posting_hour")
        if best_day and best_hour:
            ops.append(f"Optimize posting schedule — {best_day} at {best_hour} shows highest engagement")
        ops.append("Leverage Stories and Reels for higher organic reach")
        ops.append("Engage with commenter questions to boost comment velocity")
        return ops

    def _why(self, brand: Dict, engagement: Dict, sentiment: Dict) -> str:
        u = brand.get("username", "This brand")
        parts = [f"@{u} achieves strong performance"]
        if engagement.get("avg_engagement_rate", 0) > 2:
            parts.append(f"through high engagement ({engagement['avg_engagement_rate']:.1f}%)")
        if sentiment.get("positive_pct", 0) > 60:
            parts.append(f"and a positive community ({sentiment['positive_pct']:.0f}% positive)")
        freq = engagement.get("posting_frequency_days")
        if freq and freq < 3:
            parts.append(f"supported by consistent posting (every {freq:.1f} days)")
        parts.append("reflecting strong brand-community alignment in the Egyptian market.")
        return " ".join(parts)

    async def generate(
        self,
        brand: Dict[str, Any],
        engagement: Dict[str, Any],
        sentiment: Dict[str, Any],
    ) -> Dict[str, Any]:
        insight = {
            "why_successful": self._why(brand, engagement, sentiment),
            "strengths": self._strengths(brand, engagement, sentiment),
            "weaknesses": self._weaknesses(engagement, sentiment),
            "opportunities": self._opportunities(engagement),
            "best_posting_time": {
                "day": engagement.get("best_posting_day"),
                "hour": engagement.get("best_posting_hour"),
            },
        }
        if self.use_ai:
            insight["ai_summary"] = await self._ai_summary(brand, engagement, sentiment)
        return insight

    async def _ai_summary(self, brand: Dict, engagement: Dict, sentiment: Dict) -> str:
        prompt = f"""You are a social media analyst for Egyptian fashion brands.

Brand: @{brand.get('username')}
Score: {brand.get('score', 0)}/100
Followers: {engagement.get('followers', 0)}
Avg engagement rate: {engagement.get('avg_engagement_rate', 0):.2f}%
Avg likes/post: {engagement.get('avg_likes_per_post', 0):.0f}
Sentiment: {sentiment.get('positive_pct', 0):.0f}% positive

Write 3-4 sentences explaining why this brand performs well, what its content strategy seems to be, and one recommendation for competitors. Be data-driven and actionable."""
        try:
            return await self._llm.complete(prompt, tier="quality", max_tokens=300)
        except Exception as e:
            logger.warning("ai_summary_failed", error=str(e))
            return self._why(brand, engagement, sentiment)
