"""
Instagram Content Intelligence Analyzer.

Unified analysis engine that wraps caption NLP, hook extraction,
CTA detection, viral scoring, and AI prompt generation into a single
structured pipeline per post.

Integrates with existing:
  - hook_extractor     (classify_hook, extract_hook_text, extract_cta, extract_hashtags)
  - content_dna        (analyze_post_dna)
  - viral_scorer       (ViralScorer)
  - llm_client         (LLMClient)
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.services.analysis.content_dna import analyze_post_dna
from app.services.analysis.hook_extractor import (
    classify_hook,
    extract_cta,
    extract_hashtags,
    extract_hook_text,
    build_hook_framework,
)
from app.services.analysis.viral_scorer import ViralScorer
from app.services.llm_client import LLMClient

logger = get_logger("content_analyzer")

_viral_scorer = ViralScorer()

# ── Psychological trigger patterns ────────────────────────────────────────────

_TRIGGER_PATTERNS: Dict[str, List[str]] = {
    "social_proof":   [r"\d+[\s]*الاف", r"best.?seller", r"كلهم", r"rated", r"reviews", r"تقييمات"],
    "urgency":        [r"اخر", r"محدود", r"limited", r"last chance", r"today only", r"بسرعة"],
    "fomo":           [r"لا تفوتك", r"don't miss", r"selling out", r"محدود جداً", r"آخر فرصة"],
    "aspiration":     [r"حلم", r"هدف", r"dream", r"aspire", r"inspire", r"تستحق"],
    "curiosity":      [r"السر", r"secret", r"اكتشف", r"did you know", r"هل تعرف"],
    "exclusivity":    [r"حصري", r"vip", r"exclusive", r"للمميزين", r"premium"],
    "transformation": [r"قبل وبعد", r"before.?after", r"تحول", r"transformation", r"results"],
    "authority":      [r"خبير", r"expert", r"official", r"رسمي", r"certified"],
    "reciprocity":    [r"مجانا", r"free", r"هدية", r"gift", r"bonus", r"كوبون"],
    "community":      [r"معانا", r"join us", r"community", r"انضم", r"عيلتنا"],
}
_TRIGGER_RE: Dict[str, List[re.Pattern]] = {
    k: [re.compile(p, re.IGNORECASE) for p in v]
    for k, v in _TRIGGER_PATTERNS.items()
}

# ── Tone signals ──────────────────────────────────────────────────────────────

_TONE_MAP: Dict[str, List[str]] = {
    "promotional":    ["sale", "discount", "offer", "اشتري", "للطلب", "خصم", "عرض", "buy", "shop"],
    "inspirational":  ["inspire", "dream", "confidence", "بثقة", "حلم", "تستحقي", "amazing"],
    "lifestyle":      ["look", "vibe", "aesthetic", "ستايل", "لوك", "mood", "outfit"],
    "educational":    ["learn", "tip", "how to", "guide", "تعلم", "نصيحة", "طريقة"],
    "humorous":       ["lol", "😂", "haha", "funny", "مضحك", "😄", "هههه"],
    "engagement":     ["comment", "tag", "tell us", "رأيك", "شاركنا", "تعليق"],
    "storytelling":   ["story", "journey", "قصة", "رحلة", "قبل", "بعد", "كنت"],
    "urgency":        ["hurry", "limited", "last", "محدود", "اخر", "بسرعة", "لا تفوتك"],
}

# ── Storytelling structures ───────────────────────────────────────────────────

_STORY_STRUCTURES: Dict[str, re.Pattern] = {
    "problem_solution":   re.compile(r"(كنت.{0,50}(بتعاني|مش قادر)|problem|challenge|struggle)", re.I),
    "before_after":       re.compile(r"(قبل وبعد|before.?after|من.{0,20}لـ)", re.I),
    "journey_reveal":     re.compile(r"(رحلة|journey|من اول|started from|beg[ia]n)", re.I),
    "question_answer":    re.compile(r"^[؀-ۿ\w ]{0,20}\?", re.I | re.M),
    "hook_story_cta":     re.compile(r"(.{20,}[\n.!]){2,}", re.I),
    "direct_offer":       re.compile(r"(اشتري|shop now|buy now|اطلب|order)", re.I),
}

_CONTENT_CATEGORIES: Dict[str, List[str]] = {
    "product_showcase":   ["منتج", "product", "collection", "كوليكشن", "design", "تصميم"],
    "lifestyle_content":  ["look", "vibe", "life", "حياة", "ستايل", "outfit", "mood"],
    "educational":        ["tip", "نصيحة", "how to", "guide", "learn", "تعلم"],
    "promotion_sale":     ["sale", "خصم", "discount", "offer", "عرض", "كوبون", "free"],
    "user_generated":     ["tag", "share", "repost", "review", "تقييم", "تجربة"],
    "behind_scenes":      ["behind", "making", "team", "خلف الكواليس", "كيف بنعمل"],
    "social_proof":       ["testimonial", "review", "تجربة", "شهادة", "customer"],
    "brand_story":        ["story", "brand", "mission", "values", "قصة", "رسالة"],
}


class InstagramContentAnalyzer:
    """
    Unified Instagram content intelligence engine.

    Wraps rule-based NLP analysis with optional LLM enrichment.
    Every method is safe to call without LLM credentials — falls back to
    deterministic rule-based results.
    """

    def __init__(self):
        self._llm = LLMClient()

    # ── Primary method — full post analysis ───────────────────────────────────

    def analyze_post(
        self,
        post: Dict[str, Any],
        *,
        followers: int = 0,
        visual_analysis: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Run the complete content intelligence pipeline on a single post.
        Returns a flat analysis dict suitable for API response or DB storage.
        """
        caption = post.get("caption") or ""
        likes = int(post.get("likes", 0) or 0)
        comments_count = int(post.get("comments_count", 0) or 0)
        views = int(post.get("views", 0) or 0)

        # Core extractions
        hook_type, hook_confidence = classify_hook(caption)
        hook_text = extract_hook_text(caption)
        hook_framework = build_hook_framework(hook_type, hook_text)
        cta_type = extract_cta(caption)
        hashtags = extract_hashtags(caption)
        mentions = self.extract_mentions(caption)

        # DNA
        dna = analyze_post_dna(post)
        cap_dna = dna.get("caption_dna", {})

        # Scores
        scores = _viral_scorer.score_post(
            post, max(followers, 1),
            comment_texts=[
                c.get("text") or c.get("comment", "")
                for c in (post.get("comments") or [])
            ],
        )

        # Higher-level analysis
        tone = self.detect_tone(caption)
        content_style = self.detect_content_style(post, visual_analysis)
        visual_style = self.detect_visual_style(visual_analysis)
        storytelling = self.detect_storytelling_structure(caption)
        triggers = self.detect_psychological_triggers(caption)
        content_category = self.detect_content_category(caption, post)
        is_arabic = bool(re.search(r"[؀-ۿ]", caption))

        logger.info(
            "[🧠] content_analysis_complete",
            username=post.get("username", ""),
            hook_type=hook_type,
            viral_score=scores["viral_score"],
            triggers=triggers,
        )

        return {
            # Hook intelligence
            "hook_type": hook_type,
            "hook_confidence": hook_confidence,
            "hook_text": hook_text,
            "hook_framework": hook_framework,
            # Caption structure
            "cta_type": cta_type,
            "hashtags": hashtags,
            "mentions": mentions,
            "tone_of_voice": tone,
            "storytelling_structure": storytelling,
            "content_style": content_style,
            "content_category": content_category,
            "is_arabic": is_arabic,
            "word_count": cap_dna.get("word_count", len(caption.split())),
            "has_emojis": cap_dna.get("has_emojis", bool(re.search(r"[\U0001F300-\U0001FFFF]", caption))),
            "persuasion_structure": cap_dna.get("persuasion_structure", "direct_cta"),
            # Psychological triggers
            "psychological_triggers": triggers,
            "emotional_triggers": cap_dna.get("emotions", []),
            # Visual intelligence
            "visual_style": visual_style,
            "design_style": content_style,
            # Scores
            "viral_score": scores["viral_score"],
            "engagement_score": scores["engagement_score"],
            "engagement_rate": scores["engagement_rate"],
        }

    # ── Extraction methods ────────────────────────────────────────────────────

    def extract_hook(self, caption: str) -> str:
        """Return the opening hook text."""
        return extract_hook_text(caption)

    def extract_cta(self, caption: str) -> Optional[str]:
        """Return CTA type if detected."""
        return extract_cta(caption)

    def extract_hashtags(self, caption: str) -> List[str]:
        """Return all hashtags from caption."""
        return extract_hashtags(caption)

    def extract_mentions(self, caption: str) -> List[str]:
        """Return all @mentions from caption."""
        if not caption:
            return []
        return re.findall(r"@(\w+)", caption)

    # ── Detection methods ─────────────────────────────────────────────────────

    def detect_tone(self, caption: str) -> str:
        """
        Detect primary tone of voice.
        Returns: 'promotional' | 'inspirational' | 'lifestyle' | 'educational'
                 | 'humorous' | 'engagement' | 'storytelling' | 'urgency'
        """
        lower = (caption or "").lower()
        scores = {
            tone: sum(1 for w in words if w.lower() in lower)
            for tone, words in _TONE_MAP.items()
        }
        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else "lifestyle"

    def detect_content_style(
        self,
        post: Dict[str, Any],
        visual_analysis: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Classify content production style.
        Returns: 'ugc_authentic' | 'studio_commercial' | 'editorial_fashion'
                 | 'lifestyle_influencer' | 'minimal_product' | 'dynamic_reel'
                 | 'meme_humor' | 'educational_carousel'
        """
        is_video = post.get("is_video") or post.get("content_type") in ("reel", "video")
        content_type = post.get("content_type", "post")
        caption = post.get("caption") or ""

        if content_type == "carousel" and any(w in caption.lower() for w in ["tip", "step", "نصيحة", "تعلم"]):
            return "educational_carousel"
        if is_video:
            return "dynamic_reel"
        if visual_analysis:
            aesthetic = visual_analysis.get("aesthetic_category", "")
            if aesthetic == "ugc_authentic":
                return "ugc_authentic"
            if aesthetic in ("luxury_fashion", "editorial_art"):
                return "editorial_fashion"
        if any(w in caption.lower() for w in ["😂", "haha", "مضحك", "lol"]):
            return "meme_humor"
        return "lifestyle_influencer"

    def detect_visual_style(self, visual_analysis: Optional[Dict[str, Any]] = None) -> str:
        """Return visual style from image analysis, or 'unknown' if not available."""
        if not visual_analysis:
            return "unknown"
        return visual_analysis.get("visual_style", "minimal_clean")

    def detect_storytelling_structure(self, caption: str) -> str:
        """
        Classify the narrative structure of the caption.
        Returns: 'problem_solution' | 'before_after' | 'journey_reveal'
                 | 'question_answer' | 'hook_story_cta' | 'direct_offer' | 'descriptive'
        """
        for structure, pattern in _STORY_STRUCTURES.items():
            if pattern.search(caption or ""):
                return structure
        return "descriptive"

    def detect_psychological_triggers(self, caption: str) -> List[str]:
        """
        Detect active psychological persuasion triggers in the caption.
        Returns list of trigger names found.
        """
        lower = (caption or "").lower()
        found = []
        for trigger, patterns in _TRIGGER_RE.items():
            if any(p.search(lower) for p in patterns):
                found.append(trigger)
        return found

    def detect_content_category(self, caption: str, post: Dict[str, Any]) -> str:
        """
        Classify the primary content category.
        """
        lower = (caption or "").lower()
        for category, keywords in _CONTENT_CATEGORIES.items():
            if any(kw.lower() in lower for kw in keywords):
                return category
        if post.get("is_video") or post.get("content_type") == "reel":
            return "lifestyle_content"
        return "product_showcase"

    def calculate_viral_score(self, post: Dict[str, Any], followers: int) -> float:
        """Compute viral score using ViralScorer."""
        return _viral_scorer.post_viral_score(
            post.get("likes", 0) or 0,
            post.get("comments_count", 0) or 0,
            max(followers, 1),
            views=post.get("views", 0) or 0,
        )

    # ── Prompt generation ─────────────────────────────────────────────────────

    def generate_recreation_prompt(
        self,
        post: Dict[str, Any],
        analysis: Optional[Dict[str, Any]] = None,
        visual_analysis: Optional[Dict[str, Any]] = None,
        niche: str = "fashion",
    ) -> str:
        """
        Build a step-by-step content recreation guide for a human creator.
        Rule-based — no LLM required.
        """
        hook_type = (analysis or {}).get("hook_type", "direct")
        hook_text = (analysis or {}).get("hook_text", "")
        visual_style = (visual_analysis or {}).get("visual_style", "minimal_clean")
        colors = (visual_analysis or {}).get("dominant_colors", [])
        color_desc = ", ".join(c.get("name", "neutral") for c in colors[:3]) if colors else "neutral tones"
        tone = (analysis or {}).get("tone_of_voice", "lifestyle")
        is_video = post.get("is_video") or post.get("content_type") == "reel"

        steps = [
            f"1. FORMAT: {'Film a 7-15s Reel' if is_video else 'Create a high-quality static image or carousel'}. "
            f"Use {visual_style.replace('_', ' ')} aesthetic with {color_desc} color palette.",

            f"2. HOOK: Open with a '{hook_type}' hook — \"{hook_text[:80]}\" — "
            f"this must be the FIRST thing visible (overlay text or opening frame).",

            f"3. VISUAL: Shoot in {(visual_analysis or {}).get('composition_style', 'center-focused')} composition. "
            f"Lighting: {(visual_analysis or {}).get('lighting_style', 'natural daylight')}.",

            f"4. CAPTION: Write in {tone} tone. "
            f"Include {len(post.get('caption', '').split()) // 10 * 10 or 30}+ words. "
            f"Use Egyptian Arabic with relevant emojis.",

            f"5. HASHTAGS: Mix 3 niche hashtags (#{niche}egypt, #{niche}fashion) + "
            f"3 broad hashtags (#fashion #style #egyptian) + 3 brand-specific hashtags.",

            f"6. CTA: End with a direct action — {(analysis or {}).get('cta_type', 'link_in_bio')} style. "
            f"Keep it single and frictionless.",

            f"7. TIMING: Post between 7–9 PM Cairo time (peak Egyptian Instagram engagement window).",

            f"8. ENGAGEMENT: Reply to first 10 comments within 30 minutes to boost algorithmic reach.",
        ]
        return "\n".join(steps)

    async def generate_ai_hook_variations(
        self,
        hook_text: str,
        hook_type: str,
        niche: str = "fashion",
        count: int = 5,
    ) -> List[str]:
        """Generate LLM-powered hook variations (or rule-based fallback)."""
        if not self._llm.available:
            return self._fallback_hook_variations(hook_type, niche, count)

        prompt = f"""You are an expert Egyptian Arabic copywriter for {niche} brands.

Generate {count} variations of this '{hook_type}' hook in Egyptian Arabic dialect.
Original: "{hook_text}"

Rules:
- Max 15 words each
- Egyptian dialect (عامية مصرية)
- Emotionally resonant
- Keep the {hook_type} psychology
- Number each: 1. 2. 3. etc.

Return ONLY the numbered list."""
        try:
            text = (await self._llm.complete(prompt, tier="volume", max_tokens=300)).strip()
            lines = [
                ln.strip().lstrip("0123456789.-) ").strip()
                for ln in text.split("\n")
                if ln.strip() and len(ln.strip()) > 3
            ]
            return [ln for ln in lines if ln][:count]
        except Exception as e:
            logger.warning("[⚠️] hook_variations_llm_failed", error=str(e))
            return self._fallback_hook_variations(hook_type, niche, count)

    @staticmethod
    def _fallback_hook_variations(hook_type: str, niche: str, count: int) -> List[str]:
        templates: Dict[str, List[str]] = {
            "curiosity":      ["هل تعرف السر وراء ✨", "اكتشف اللي مش بيعرفوش كتير 🔍", "مش هتصدق اللي هنقولك ده 👀"],
            "emotional":      ["احساس مش هيتنسى أبداً 💕", "لما بتلبسي وبتحسي بالفرق 🌟", "الجمال الحقيقي ده 💫"],
            "social_proof":   ["أكتر من 10K ست اختارت ده ⭐", "الكل بيتكلم عنه دلوقتي 🔥", "Best seller الأسبوع ده"],
            "urgency":        ["آخر 24 ساعة ⏰🔥", "الكمية اوشكت تخلص ❗", "لا تفوتك — متأخرش"],
            "direct":         ["متاح دلوقتي للطلب 🛍️", "اطلبي وهنوصله لباب بيتك ✅", "للطلب اضغطي الرابط ⬇️"],
            "exclusivity":    ["مش لكل الناس ✨", "حصري لأصحاب الذوق الرفيع 👑", "VIP collection — محدود 🌟"],
            "transformation": ["قبل وبعد — الفرق بيبان 🔄", "التغيير اللي كنت بتدوري عليه ✨", "وصلتي للي بتتمنيه 🎯"],
            "storytelling":   ["قصة بدأت من الصفر 📖", "رحلة تستحق تتحكيها 🌱", "عمري ما كنت أتخيل ده 💭"],
            "question":       ["إيه أكتر حاجة بتحبيها في ستايلك؟ 🤔", "لو عندك مناسبة — هتلبسي ايه؟", "ايه اللي بيفرق في انتي؟"],
            "controversy":    ["رأي صريح: معظم الماركات بتخدعك 🔥", "ليه بتدفعي أكتر ومش بتاخدي الجودة؟", "الحقيقة اللي مش بيقولهالك"],
        }
        variants = templates.get(hook_type, templates["direct"])
        while len(variants) < count:
            variants += variants
        return [v.replace("نيش", niche) for v in variants[:count]]

    # ── Brand-level analysis ──────────────────────────────────────────────────

    def analyze_brand_content_strategy(
        self,
        posts: List[Dict[str, Any]],
        followers: int = 0,
    ) -> Dict[str, Any]:
        """
        Aggregate content strategy analysis across all posts for a brand.
        Returns dominant patterns, top hooks, content mix, and strategy blueprint.
        """
        if not posts:
            return {}

        hook_counter: Counter = Counter()
        tone_counter: Counter = Counter()
        trigger_counter: Counter = Counter()
        cta_counter: Counter = Counter()
        category_counter: Counter = Counter()
        viral_scores: List[float] = []
        all_hashtags: List[str] = []

        for post in posts:
            analysis = self.analyze_post(post, followers=followers)
            hook_counter[analysis["hook_type"]] += 1
            tone_counter[analysis["tone_of_voice"]] += 1
            cta_type = analysis.get("cta_type")
            if cta_type:
                cta_counter[cta_type] += 1
            for t in analysis["psychological_triggers"]:
                trigger_counter[t] += 1
            category_counter[analysis["content_category"]] += 1
            viral_scores.append(analysis["viral_score"])
            all_hashtags.extend(analysis["hashtags"])

        avg_viral = round(sum(viral_scores) / max(len(viral_scores), 1), 2)
        top_hashtag_counter: Counter = Counter(all_hashtags)

        dominant_hook = hook_counter.most_common(1)[0][0] if hook_counter else "direct"
        dominant_tone = tone_counter.most_common(1)[0][0] if tone_counter else "lifestyle"

        blueprint = (
            f"This brand predominantly uses '{dominant_hook}' hooks in a '{dominant_tone}' tone. "
            f"Their top psychological triggers are: {', '.join(t for t, _ in trigger_counter.most_common(3))}. "
            f"Replicate with: {build_hook_framework(dominant_hook, '')} structure + "
            f"Egyptian Arabic dialect + strong visual."
        )

        return {
            "dominant_hook_type": dominant_hook,
            "hook_distribution": dict(hook_counter.most_common()),
            "dominant_tone": dominant_tone,
            "tone_distribution": dict(tone_counter.most_common()),
            "top_psychological_triggers": [t for t, _ in trigger_counter.most_common(5)],
            "dominant_cta": cta_counter.most_common(1)[0][0] if cta_counter else None,
            "content_category_mix": dict(category_counter.most_common()),
            "avg_viral_score": avg_viral,
            "top_hashtags": [{"tag": t, "count": c} for t, c in top_hashtag_counter.most_common(15)],
            "total_posts_analyzed": len(posts),
            "strategy_blueprint": blueprint,
        }
