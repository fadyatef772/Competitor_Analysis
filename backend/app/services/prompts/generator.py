"""
AI Prompt Generator — creates actionable content prompts from viral post DNA.
Falls back to rule-based prompts when no LLM key is configured.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from app.core.logging import get_logger
from app.services.llm_client import LLMClient

logger = get_logger("prompt_generator")


class PromptGenerator:
    def __init__(self):
        self._llm = LLMClient()

    async def generate(
        self,
        *,
        caption: str,
        hook_type: str,
        hook_text: str,
        emotional_triggers: List[str],
        why_it_worked: str,
        username: str,
        niche: str = "fashion",
        viral_score: float = 0.0,
    ) -> Dict[str, Any]:
        if self._llm.available:
            return await self._llm_generate(
                caption=caption,
                hook_type=hook_type,
                hook_text=hook_text,
                emotional_triggers=emotional_triggers,
                why_it_worked=why_it_worked,
                username=username,
                niche=niche,
                viral_score=viral_score,
            )
        return self._rule_based_generate(
            hook_type=hook_type,
            hook_text=hook_text,
            emotional_triggers=emotional_triggers,
            niche=niche,
        )

    async def _llm_generate(
        self,
        *,
        caption: str,
        hook_type: str,
        hook_text: str,
        emotional_triggers: List[str],
        why_it_worked: str,
        username: str,
        niche: str,
        viral_score: float,
    ) -> Dict[str, Any]:
        prompt = self._build_llm_prompt(
            caption=caption,
            hook_type=hook_type,
            hook_text=hook_text,
            emotional_triggers=emotional_triggers,
            why_it_worked=why_it_worked,
            username=username,
            niche=niche,
            viral_score=viral_score,
        )
        try:
            text = (await self._llm.complete(prompt, tier="volume", max_tokens=1200)).strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            return json.loads(text.strip())
        except Exception as e:
            logger.warning("prompt_generator_llm_failed", error=str(e))
            return self._rule_based_generate(
                hook_type=hook_type,
                hook_text=hook_text,
                emotional_triggers=emotional_triggers,
                niche=niche,
            )

    @staticmethod
    def _build_llm_prompt(
        *,
        caption: str,
        hook_type: str,
        hook_text: str,
        emotional_triggers: List[str],
        why_it_worked: str,
        username: str,
        niche: str,
        viral_score: float,
    ) -> str:
        return f"""You are an expert Egyptian Arabic content strategist and advertising copywriter.

Analyze this viral Instagram post from @{username} (viral score: {viral_score:.0f}) and generate actionable prompts to replicate it.

Post Data:
- Niche: {niche}
- Hook Type: {hook_type}
- Hook Opening: "{hook_text}"
- Emotional Triggers: {', '.join(emotional_triggers) or 'none'}
- Why It Worked: {why_it_worked}
- Caption: "{caption[:400]}"

Generate 4 specific, actionable prompts in JSON format with these exact keys:

{{
  "image_prompt": "Detailed visual direction for Midjourney/DALL-E to create a similar image for the Egyptian {niche} market. Include composition, lighting, colors, styling, cultural elements. 2-3 sentences.",
  "caption_prompt": "Ready-to-use Egyptian Arabic caption using the same {hook_type} hook mechanic. Include Arabic text + emojis + CTA. 3-5 lines.",
  "recreation_prompt": "Step-by-step instructions for a content creator to recreate this post concept. Include visual setup, text overlay, audio direction if video, posting strategy. 4-6 numbered steps.",
  "campaign_prompt": "A 3-post campaign brief using this viral formula: Post 1 (awareness using {hook_type} hook), Post 2 (engagement + social proof), Post 3 (conversion with urgency). One paragraph per post."
}}

CRITICAL: Return ONLY valid JSON. No markdown, no explanation outside the JSON."""

    @staticmethod
    def _rule_based_generate(
        *,
        hook_type: str,
        hook_text: str,
        emotional_triggers: List[str],
        niche: str,
    ) -> Dict[str, Any]:
        image_directions: Dict[str, str] = {
            "curiosity":      "Partially revealed product with dramatic studio lighting and mysterious composition",
            "emotional":      "Authentic lifestyle moment with warm golden hour lighting and natural styling",
            "social_proof":   "Flat lay with positive review text overlays on clean white background",
            "storytelling":   "Before-and-after split composition with consistent branding",
            "urgency":        "Bold countdown timer overlay on product close-up with high-contrast red accents",
            "exclusivity":    "Luxury editorial style with moody dark background and premium gold accents",
            "transformation": "Dynamic split-screen showing transformation with bright energetic lighting",
            "question":       "Direct eye-contact portrait with question text in bold Arabic typography",
            "controversy":    "Bold graphic with contrasting text and attention-grabbing composition",
            "direct":         "Clean product flat lay on neutral background with clear price and CTA",
        }
        captions: Dict[str, str] = {
            "curiosity":      f"مش هتصدقي اللي اكتشفناه في عالم {niche} الموسم ده 👀\nفضولك كبير؟ الإجابة في الصورة الجاية\nاحجزي دلوقتي قبل ما الكمية تخلص ⬇️",
            "emotional":      f"لما بتلبسي وبتحسي إن العالم كله بيبص عليكي 💫\nده مش مجرد {niche}، ده احساس مش هيتنسى\nاطلبي دلوقتي ❤️ ⬇️",
            "social_proof":   f"أكتر من 10,000 ست مصرية اختارت التصميم ده الأسبوع ده ⭐\nانضمي للعيلة وجربي الفرق بنفسك\nاطلبي دلوقتي ⬇️",
            "urgency":        f"آخر 48 ساعة للعرض ده ⏰🔥\nالكمية محدودة جداً وبتخلص بسرعة\nاطلبي دلوقتي قبل ما يخلص ⬇️",
            "exclusivity":    f"مش لكل الناس — ده لمن تعرف قيمة نفسها ✨\nكوليكشن محدود لأصحاب الذوق الرفيع\nالطلبات مفتوحة دلوقتي فقط ⬇️",
            "transformation": f"قبل وبعد — الفرق اللي بيغير كل حاجة ✨\nالثقة مش بس ملبس، هي طريقة تفكير\nاحنا هنساعدك توصلي ⬇️",
            "storytelling":   f"حكاية بدأت بإنها مش لاقية حاجة تعبر عن شخصيتها 💭\nلغاية ما لقت المجموعة دي\nوبقت هي الكلكشن ⬇️",
            "question":       f"إيه اللي بيخلي ستات كتير تتكلم عن {niche} ده؟ 🤔\nالجواب في التجربة\nجربيه دلوقتي ⬇️",
            "controversy":    f"رأي صريح: معظم {niche} في السوق مش يسوى فلوسك 🔥\nاحنا بنعمل الفرق — اتحدينا نثبت ده\nاطلبي وشوفي ⬇️",
            "direct":         f"متاح دلوقتي للطلب 🛍️\nجودة عالية + توصيل سريع لباب بيتك\nاضغطي الرابط في البايو ⬇️",
        }
        img_dir = image_directions.get(hook_type, image_directions["direct"])
        caption = captions.get(hook_type, captions["direct"])
        triggers_str = ", ".join(emotional_triggers[:2]) if emotional_triggers else "aspiration"

        return {
            "image_prompt": (
                f"Professional Instagram product photography for Egyptian {niche} brand. "
                f"{img_dir}. Egyptian model, warm Mediterranean skin tone, authentic local styling. "
                f"Shot on Canon R5, 85mm lens, f/1.8. High-end fashion editorial quality, no filters."
            ),
            "caption_prompt": caption,
            "recreation_prompt": (
                f"1. Set up a studio or lifestyle location relevant to {niche} (neutral background or authentic home setting)\n"
                f"2. Open with the '{hook_type}' hook: \"{hook_text[:80]}\" — capture this in the first frame or first caption line\n"
                f"3. Highlight the product prominently: {img_dir.lower()}\n"
                f"4. Layer Egyptian Arabic text overlay with emotional cue ({triggers_str})\n"
                f"5. Close with a single, clear CTA pointing to bio link\n"
                f"6. Post between 7–9 PM Cairo time (peak Egyptian Instagram hours) on Tuesday or Wednesday"
            ),
            "campaign_prompt": (
                f"Post 1 — Awareness: Use the '{hook_type}' hook to introduce the product concept without a hard sell. "
                f"Goal: saves and profile visits. No price mention.\n\n"
                f"Post 2 — Engagement: Share 3 real customer micro-testimonials as text carousel. "
                f"Ask a question in the caption ('من جربته, قولنا رأيك؟'). Reply to every comment in the first hour.\n\n"
                f"Post 3 — Conversion: Limited-time offer with countdown urgency. Direct link in bio. "
                f"Mirror the visual style of Post 1 for brand consistency. Include price and shipping CTA."
            ),
        }
