"""
AI Reverse Engineering Engine.

For each viral post, explains WHY it performed well.
Falls back to rule-based analysis when no LLM key is set.

LLM routing (via LLMClient):
  - reverse_engineer: quality tier (Sonnet / llama-3.3-70b)
  - hook_variations:  volume tier  (Haiku  / llama-3.1-8b)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.services.analysis.content_dna import analyze_post_dna
from app.services.analysis.hook_extractor import classify_hook, extract_hook_text
from app.services.llm_client import LLMClient

logger = get_logger("reverse_engineer")


class ReverseEngineer:
    def __init__(self):
        self._llm = LLMClient()

    async def reverse_engineer_post(
        self,
        post: Dict[str, Any],
        brand_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Full AI reverse engineering for a single viral post.
        Falls back to rule-based analysis if no API key.
        """
        caption = post.get("caption") or ""
        likes = post.get("likes", 0) or 0
        comments = post.get("comments_count", 0) or 0
        er = post.get("engagement_rate", 0) or 0
        username = post.get("username", "")
        is_video = post.get("is_video", False)

        dna = analyze_post_dna(post)
        hook_type = dna["caption_dna"]["hook_type"]
        emotions = dna["caption_dna"]["emotions"]

        if self._llm.available:
            return await self._llm_analysis(
                caption, likes, comments, er, username, is_video,
                hook_type, emotions, brand_context,
            )
        return self._rule_based_analysis(caption, likes, comments, hook_type, emotions, is_video)

    async def _llm_analysis(
        self,
        caption: str,
        likes: int,
        comments: int,
        er: float,
        username: str,
        is_video: bool,
        hook_type: str,
        emotions: List[str],
        brand_context: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        context_str = ""
        if brand_context:
            context_str = f"""
Brand context:
- Followers: {brand_context.get('followers', 'unknown')}
- Niche: {brand_context.get('niche', 'fashion')}
- Avg ER: {brand_context.get('avg_engagement_rate', 0):.2f}%
"""
        prompt = f"""You are an expert Egyptian digital marketing strategist specializing in viral content for Arabic-speaking fashion audiences.

Analyze this viral Instagram {' Reel' if is_video else 'post'} and reverse-engineer why it performed well.

Post Data:
- Username: @{username}
- Likes: {likes:,}
- Comments: {comments:,}
- Engagement Rate: {er:.2f}%
- Content Type: {'Video/Reel' if is_video else 'Image/Carousel'}
- Hook Type (detected): {hook_type}
- Emotional triggers (detected): {', '.join(emotions) or 'none'}
{context_str}
Caption:
\"\"\"
{caption[:600]}
\"\"\"

Provide a structured analysis in JSON format with these exact keys:
{{
  "why_it_worked": "2-3 sentence summary of the main success factors",
  "emotional_psychology": ["factor1", "factor2", "factor3"],
  "visual_psychology": ["what visual elements likely drove engagement"],
  "storytelling_structure": "brief description of narrative arc",
  "cultural_relevance": "how it connects to Egyptian/Arabic audience specifically",
  "retention_hooks": ["what made people stop scrolling"],
  "cta_effectiveness": "analysis of the call to action",
  "replication_framework": "1-sentence blueprint for recreating this structure",
  "recommendations": ["actionable tip 1", "actionable tip 2", "actionable tip 3"]
}}

Focus on Egyptian market psychology, Arabic cultural triggers, and actionable insights.
Return ONLY valid JSON."""

        try:
            import json
            text = (await self._llm.complete(prompt, tier="quality", max_tokens=800)).strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            return json.loads(text.strip())
        except Exception as e:
            logger.warning("llm_reverse_engineer_failed", error=str(e))
            return self._rule_based_analysis(caption, likes, comments, hook_type, emotions, is_video)

    @staticmethod
    def _rule_based_analysis(
        caption: str,
        likes: int,
        comments: int,
        hook_type: str,
        emotions: List[str],
        is_video: bool,
    ) -> Dict[str, Any]:
        hook_text = extract_hook_text(caption)
        why_map = {
            "curiosity":     "Creates an information gap that compels audience to engage to find the answer.",
            "emotional":     "Triggers strong emotional resonance by tapping into audience feelings and desires.",
            "social_proof":  "Leverages social validation and FOMO to drive purchasing and sharing behavior.",
            "storytelling":  "Uses narrative arc to build connection and sustain attention throughout.",
            "urgency":       "Scarcity and time pressure eliminate hesitation and accelerate decision-making.",
            "exclusivity":   "Premium positioning appeals to status-conscious Egyptian consumers.",
            "transformation": "Before-after structure provides concrete proof of value proposition.",
            "question":      "Direct interrogative immediately activates cognitive engagement.",
            "controversy":   "Counter-intuitive claim drives shares and debate for reach amplification.",
            "direct":        "Clear product presentation with direct CTA serves purchase-ready audiences.",
        }
        return {
            "why_it_worked": why_map.get(hook_type, "Strong content-audience alignment drives engagement."),
            "emotional_psychology": emotions or ["aspirational", "social_belonging"],
            "visual_psychology": ["High-quality visual execution" if is_video else "Clear product imagery"],
            "storytelling_structure": f"{hook_type.replace('_', ' ').title()} hook structure",
            "cultural_relevance": "Arabic language + Egyptian dialect signals local brand authenticity",
            "retention_hooks": [hook_text[:80]] if hook_text else ["Strong opening"],
            "cta_effectiveness": "Drives direct action via clear next step",
            "replication_framework": f"[{hook_type}] opener → value demonstration → clear CTA",
            "recommendations": [
                "Test same hook type across 3 posts to validate performance",
                "A/B test Arabic vs. bilingual caption for this hook",
                "Add Egyptian dialect markers to increase cultural resonance",
            ],
        }

    async def generate_hook_variations(
        self,
        hook_text: str,
        hook_type: str,
        niche: str = "fashion",
        count: int = 5,
    ) -> List[str]:
        """Generate Arabic hook variations using volume tier (fast/cheap model)."""
        if not self._llm.available:
            return self._fallback_variations(hook_type, niche)
        prompt = f"""You are an expert Egyptian Arabic copywriter.

Generate {count} alternative Arabic hook variations for this '{hook_type}' hook in the {niche} niche.

Original hook: "{hook_text}"

Rules:
- Write in Egyptian Arabic dialect
- Keep each hook under 15 words
- Maintain the {hook_type} psychological mechanic
- Make them feel fresh and native, not translated
- Number each one (1. 2. 3. etc.)

Return ONLY the numbered list, nothing else."""
        try:
            text = (await self._llm.complete(prompt, tier="volume", max_tokens=300)).strip()
            lines = [
                line.strip().lstrip("0123456789. ").strip()
                for line in text.split("\n")
                if line.strip() and any(ch.isalpha() for ch in line)
            ]
            return [ln for ln in lines if ln][:count]
        except Exception as e:
            logger.warning("hook_variations_failed", error=str(e))
            return self._fallback_variations(hook_type, niche)

    @staticmethod
    def _fallback_variations(hook_type: str, niche: str) -> List[str]:
        templates = {
            "curiosity":    ["هل تعرف السر وراء نجاح ✨", "اكتشف اللي مش بيعرفوش كتير 🔍"],
            "emotional":    ["احساس مش هيتنسى أبداً 💕", "لما بتلبسي وبتحسي بالفرق 🌟"],
            "social_proof": ["أكتر من 10K اشتروا الأسبوع ده 🔥", "اللي كل الناس بتتكلم عنه ⭐"],
            "urgency":      ["اخر 24 ساعة للعرض ⏰", "الكمية محدودة جداً — اطلبي دلوقتي"],
            "direct":       ["متاح دلوقتي للطلب 🛍️", "اطلب وهنوصله لحد بابك ✅"],
        }
        return templates.get(hook_type, ["اكتشف الجديد معانا 🌟", "لأنك تستحق الأفضل ✨"])

    async def reverse_engineer_brand(
        self,
        brand: Dict[str, Any],
        posts: List[Dict[str, Any]],
        top_n: int = 5,
    ) -> Dict[str, Any]:
        """Reverse engineer the top N viral posts for a brand."""
        if not posts:
            return {"analyses": [], "brand_blueprint": "No posts available for analysis"}

        # Sort by engagement and take top N
        sorted_posts = sorted(
            posts,
            key=lambda p: (p.get("likes", 0) or 0) + (p.get("comments_count", 0) or 0),
            reverse=True,
        )[:top_n]

        analyses = []
        for p in sorted_posts:
            analysis = await self.reverse_engineer_post(p, brand_context=brand)
            analyses.append({
                "post_id": p.get("post_id"),
                "likes": p.get("likes", 0),
                "analysis": analysis,
            })

        # Generate brand blueprint
        hook_types = [analyze_post_dna(p)["caption_dna"]["hook_type"] for p in sorted_posts]
        from collections import Counter
        dominant_hook = Counter(hook_types).most_common(1)[0][0] if hook_types else "direct"

        blueprint = (
            f"Brand consistently uses '{dominant_hook}' hooks. "
            f"Replicate this structure with Egyptian Arabic dialect + strong visual + single CTA."
        )

        return {"analyses": analyses, "brand_blueprint": blueprint, "dominant_hook": dominant_hook}
