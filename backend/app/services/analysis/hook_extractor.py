"""
Hook Extraction Engine.

Classifies captions into hook types and extracts reusable framework templates.
Uses rule-based detection (fast, free) + optional LLM enrichment for quality.

Hook taxonomy:
  curiosity       — opens a question / gap / mystery
  emotional       — targets feeling (fear / desire / nostalgia / pride)
  social_proof    — others did it / trending / best-seller
  storytelling    — narrative arc / before-after
  direct          — CTA-first / product-forward
  urgency         — scarcity / time pressure
  exclusivity     — VIP / limited / insider
  transformation  — before-after results
  question        — direct interrogative opener
  controversy     — bold / counter-intuitive claim
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from app.core.logging import get_logger

logger = get_logger("hook_extractor")

# ── Arabic hook pattern libraries ─────────────────────────────────────────

CURIOSITY_AR = [
    r"هل تعرف", r"اكتشف", r"السر", r"الحقيقة", r"لازم تعرف", r"مش هتصدق",
    r"اللي مش بيعرفوش", r"خبرنا", r"تخيل", r"ازاي بتعمل",
    r"ليه بيشتري", r"تعرف ليه", r"الفرق بين",
]
EMOTIONAL_AR = [
    r"احساس", r"شعور", r"من القلب", r"بحب", r"فخورة", r"دموع",
    r"مش هتندم", r"هتحبي", r"جمالك", r"ثقتك", r"حلمك", r"اللي بتحبيه",
    r"حياتك", r"ذكريات", r"اللحظة دي",
]
SOCIAL_PROOF_AR = [
    r"\d+[\s]*الاف", r"\d+k", r"الكل بيشتري", r"الاكثر مبيعا", r"best.?seller",
    r"تقييمات", r"مراجعات", r"كلهم", r"الجميع", r"انضم", r"اكتر من",
    r"موثوق", r"اشترى معانا",
]
STORYTELLING_AR = [
    r"كنت زمان", r"قبل كده", r"لما بدأت", r"قصتي", r"حكاية",
    r"من اول", r"التغيير", r"رحلة", r"بدأت من", r"الفرق",
    r"كنت بتعاني", r"وصلت",
]
URGENCY_AR = [
    r"اخر", r"محدود", r"قبل ما ينتهي", r"العرض لفترة", r"بسرعة",
    r"اليوم بس", r"متأخرش", r"الكمية محدودة", r"آخر فرصة", r"قبل الاسعار",
    r"خلصت", r"اوشك",
]
EXCLUSIVITY_AR = [
    r"حصري", r"للمميزين", r"vip", r"خاص", r"مش لكل الناس",
    r"فقط لـ", r"premium", r"limited", r"first access", r"اول",
]
TRANSFORMATION_AR = [
    r"قبل وبعد", r"التغيير", r"من .* لـ", r"اصبحت", r"وصلت لـ",
    r"نتيجة", r"النتيجة", r"تحول", r"فرق",
]
QUESTION_AR = [
    r"ايه", r"ليه", r"ازاي", r"امتى", r"مين", r"هل ",
    r"what", r"why", r"how", r"when", r"which",
]
CONTROVERSY_AR = [
    r"عكس الكل", r"الحقيقة المرة", r"مش هيقولك", r"الناس غلط",
    r"توقف", r"ملوش حل", r"يكرهك", r"الخطأ الشائع", r"stop doing",
    r"unpopular opinion",
]
DIRECT_AR = [
    r"اشتري", r"اطلب", r"احجز", r"تسوق", r"buy now", r"shop",
    r"لينك في البايو", r"link in bio", r"اضغط", r"خذ",
]

# English patterns (same taxonomy)
CURIOSITY_EN = [r"did you know", r"secret", r"you won't believe", r"what if", r"discover"]
EMOTIONAL_EN = [r"feel", r"love", r"heart", r"beautiful", r"dream", r"proud", r"emotional"]
SOCIAL_PROOF_EN = [r"best.?seller", r"sold out", r"everyone is", r"thousands", r"rated", r"reviews"]
STORYTELLING_EN = [r"story", r"journey", r"used to", r"before i", r"how i went", r"transformation"]
URGENCY_EN = [r"limited time", r"last chance", r"only \d+", r"hurry", r"ends soon", r"today only"]
EXCLUSIVITY_EN = [r"exclusive", r"vip", r"premium", r"limited edition", r"members only", r"first access"]
TRANSFORMATION_EN = [r"before.?after", r"transformation", r"changed my", r"results", r"went from"]
QUESTION_EN = [r"^what ", r"^why ", r"^how ", r"^are you ", r"^do you ", r"^have you "]
CONTROVERSY_EN = [r"unpopular opinion", r"stop doing", r"everyone's wrong", r"truth about", r"they don't want"]
DIRECT_EN = [r"shop now", r"buy now", r"link in bio", r"order", r"click", r"get yours"]

_PATTERNS: Dict[str, List[str]] = {
    "curiosity":     CURIOSITY_AR + CURIOSITY_EN,
    "emotional":     EMOTIONAL_AR + EMOTIONAL_EN,
    "social_proof":  SOCIAL_PROOF_AR + SOCIAL_PROOF_EN,
    "storytelling":  STORYTELLING_AR + STORYTELLING_EN,
    "urgency":       URGENCY_AR + URGENCY_EN,
    "exclusivity":   EXCLUSIVITY_AR + EXCLUSIVITY_EN,
    "transformation": TRANSFORMATION_AR + TRANSFORMATION_EN,
    "question":      QUESTION_AR + QUESTION_EN,
    "controversy":   CONTROVERSY_AR + CONTROVERSY_EN,
    "direct":        DIRECT_AR + DIRECT_EN,
}

_COMPILED: Dict[str, List[re.Pattern]] = {
    hook_type: [re.compile(p, re.IGNORECASE) for p in patterns]
    for hook_type, patterns in _PATTERNS.items()
}

# Priority order (most specific → most generic)
_PRIORITY = [
    "controversy", "urgency", "exclusivity", "transformation",
    "social_proof", "storytelling", "curiosity", "question",
    "emotional", "direct",
]


def classify_hook(caption: str) -> Tuple[str, float]:
    """
    Returns (hook_type, confidence_0_to_1).
    Checks first ~120 chars (the hook is almost always the opening).
    """
    if not caption or not caption.strip():
        return "direct", 0.3
    opening = caption.strip()[:120].lower()
    scores: Dict[str, int] = {}
    for hook_type in _PRIORITY:
        hits = sum(1 for p in _COMPILED[hook_type] if p.search(opening))
        if hits:
            scores[hook_type] = hits
    if not scores:
        # fallback heuristic: ends in ? → question, ends in ! → emotional
        if opening.strip().endswith("?"):
            return "question", 0.4
        if opening.strip().endswith("!"):
            return "emotional", 0.4
        return "direct", 0.3
    best = max(scores, key=lambda t: (scores[t], _PRIORITY.index(t) * -1))
    confidence = min(1.0, 0.4 + scores[best] * 0.2)
    return best, round(confidence, 2)


def extract_hook_text(caption: str, max_chars: int = 120) -> str:
    """Return the opening hook text (first sentence or first N chars)."""
    if not caption:
        return ""
    caption = caption.strip()
    # Split on newline, period, or question mark
    for sep in ["\n", ".", "!", "?"]:
        idx = caption.find(sep)
        if 0 < idx <= max_chars:
            return caption[: idx + 1].strip()
    return caption[:max_chars].strip()


def extract_cta(caption: str) -> Optional[str]:
    """Detect and return the CTA type if present."""
    lower = caption.lower() if caption else ""
    cta_map = [
        (["link in bio", "لينك في البايو", "اضغط الرابط"], "link_in_bio"),
        (["اطلب", "احجز", "اشتري", "order", "shop now", "buy now"], "buy_now"),
        (["تواصل", "كلمنا", "dm", "message", "واتساب", "whatsapp"], "contact"),
        (["تعليق", "comment", "علق", "اكتب"], "comment"),
        (["شارك", "share", "بعت", "tag"], "share"),
        (["تابع", "follow", "subscribe"], "follow"),
    ]
    for keywords, cta_type in cta_map:
        if any(kw in lower for kw in keywords):
            return cta_type
    return None


def extract_hashtags(caption: str) -> List[str]:
    """Return all hashtags from a caption."""
    if not caption:
        return []
    return re.findall(r"#\w+", caption)


def build_hook_framework(hook_type: str, hook_text: str) -> str:
    """
    Generate a reusable structural template string.
    E.g.: curiosity → "[تساؤل/Gap] → [معلومة مدهشة] → [CTA]"
    """
    templates = {
        "curiosity":     "[فتح Gap/تساؤل] → [كشف المعلومة] → [CTA]",
        "emotional":     "[لمس مشاعر] → [الحل/المنتج] → [نتيجة عاطفية]",
        "social_proof":  "[دليل اجتماعي] → [FOMO] → [CTA]",
        "storytelling":  "[قبل: المشكلة] → [اللحظة] → [بعد: النتيجة]",
        "urgency":       "[ندرة/وقت محدود] → [المنتج] → [CTA فوري]",
        "exclusivity":   "[VIP/حصري] → [الميزة] → [طلب دخول]",
        "transformation": "[قبل] → [التغيير] → [بعد: النتيجة المذهلة]",
        "question":      "[سؤال مباشر] → [إجابة/منتج] → [CTA]",
        "controversy":   "[رأي جريء/عكس التوقع] → [تفسير] → [دعوة للنقاش]",
        "direct":        "[المنتج مباشرة] → [الميزة الرئيسية] → [CTA مباشر]",
    }
    return templates.get(hook_type, "[Hook] → [Value] → [CTA]")


class HookExtractor:
    """Extracts and classifies hooks from post captions."""

    def extract(self, post: Dict[str, Any]) -> Dict[str, Any]:
        """Return full hook analysis for a single post."""
        caption = post.get("caption") or ""
        hook_type, confidence = classify_hook(caption)
        hook_text = extract_hook_text(caption)
        framework = build_hook_framework(hook_type, hook_text)
        cta = extract_cta(caption)
        hashtags = extract_hashtags(caption)
        return {
            "hook_type": hook_type,
            "hook_confidence": confidence,
            "hook_text": hook_text,
            "hook_framework": framework,
            "cta_type": cta,
            "hashtags": hashtags,
        }

    def extract_many(self, posts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [self.extract(p) for p in posts]

    def top_hooks_by_type(
        self,
        posts: List[Dict[str, Any]],
        scored_posts: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Group hooks by type; sort by viral_score within each group.
        scored_posts: parallel list with 'viral_score' field.
        """
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for i, post in enumerate(posts):
            hook_data = self.extract(post)
            score = 0.0
            if scored_posts and i < len(scored_posts):
                score = scored_posts[i].get("viral_score", 0) or 0
            entry = {
                "username": post.get("username"),
                "hook_text": hook_data["hook_text"],
                "hook_type": hook_data["hook_type"],
                "hook_framework": hook_data["hook_framework"],
                "cta_type": hook_data["cta_type"],
                "viral_score": score,
                "likes": post.get("likes", 0),
                "comments_count": post.get("comments_count", 0),
                "caption_preview": (post.get("caption") or "")[:200],
            }
            t = hook_data["hook_type"]
            grouped.setdefault(t, []).append(entry)

        # Sort each group by viral_score desc
        for t in grouped:
            grouped[t].sort(key=lambda x: x["viral_score"], reverse=True)
        return grouped
