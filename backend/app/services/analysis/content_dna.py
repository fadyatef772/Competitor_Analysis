"""Content DNA: structural analysis of caption/hashtag patterns (v2).

Per-post analysis:
  - caption_dna  : hook type, emotions, CTA, rhythm, persuasion structure
  - hashtag_dna  : cluster categorization, strategy type
  - design_dna   : format, content type

Aggregate analysis (backward-compatible):
  - avg_caption_length, emoji_pct, cta_pct, top_hashtags, primary_tone
"""

import re
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

ARABIC_RE = re.compile(r"[؀-ۿ]")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FFFF\U00002600-\U000027BF]")
HASHTAG_RE = re.compile(r"#(\w+)")

_TONE_SIGNALS = {
    "promotional": ["sale", "discount", "offer", "order", "buy", "shop", "price",
                    "سعر", "خصم", "للطلب", "أوردر", "توصيل", "اشتري", "متاح"],
    "inspirational": ["dream", "inspire", "confidence", "beauty", "amazing", "love",
                      "جمال", "ثقة", "أحلام", "رائع", "مميز"],
    "lifestyle": ["look", "style", "fashion", "outfit", "vibe", "mood", "aesthetic",
                  "ستايل", "موضة", "لوك", "إطلالة"],
    "engagement": ["comment", "tag", "share", "tell us", "what do you think",
                   "رأيك", "شاركنا", "علق", "وسم"],
}

_CTA_WORDS = ["dm", "link in bio", "order", "shop", "click", "swipe", "comment below",
              "واتساب", "أوردر", "للطلب", "اطلب", "توصيل", "اشتري"]

# ── Per-post hook & emotion patterns (v2) ─────────────────────────────────

_HOOK_PATTERNS: Dict[str, List[str]] = {
    "curiosity":      [r"هل تعرف", r"اكتشف", r"السر", r"مش هتصدق", r"did you know", r"secret", r"discover"],
    "emotional":      [r"احساس", r"من القلب", r"بحب", r"فخور", r"حياتك", r"feel", r"love", r"dream", r"proud"],
    "social_proof":   [r"\d+[\s]*الاف", r"الاكثر مبيعا", r"best.?seller", r"كلهم", r"everyone is", r"thousands"],
    "storytelling":   [r"كنت زمان", r"قبل كده", r"قصتي", r"journey", r"used to", r"how i"],
    "urgency":        [r"اخر فرصة", r"محدود", r"بسرعة", r"limited", r"last chance", r"today only"],
    "exclusivity":    [r"حصري", r"للمميزين", r"vip", r"exclusive", r"premium", r"limited edition"],
    "transformation": [r"قبل وبعد", r"التغيير", r"تحول", r"before.?after", r"transformation", r"results"],
    "question":       [r"ايه", r"ليه", r"ازاي", r"هل ", r"^what ", r"^why ", r"^how "],
    "controversy":    [r"عكس الكل", r"الحقيقة المرة", r"unpopular opinion", r"stop doing", r"they won't tell you"],
    "direct":         [r"اشتري", r"اطلب", r"احجز", r"shop now", r"buy now", r"order"],
}

_HOOK_RE: Dict[str, List[re.Pattern]] = {
    k: [re.compile(p, re.IGNORECASE) for p in v]
    for k, v in _HOOK_PATTERNS.items()
}

_HOOK_PRIORITY = [
    "controversy", "urgency", "exclusivity", "transformation",
    "social_proof", "storytelling", "curiosity", "question", "emotional", "direct"
]

_EMOTION_PATTERNS: Dict[str, List[str]] = {
    "aspirational":         [r"حلم", r"هدف", r"تستحق", r"dream", r"aspire", r"deserve"],
    "fear_of_missing_out":  [r"محدود", r"اخر فرصة", r"limited", r"sold out", r"last chance"],
    "pride":                [r"فخور", r"فخورة", r"انجاز", r"proud", r"achievement"],
    "curiosity_emotion":    [r"سر", r"اكتشف", r"secret", r"discover"],
    "social_belonging":     [r"معانا", r"انضم", r"المجتمع", r"join us", r"community"],
    "exclusivity_emotion":  [r"حصري", r"vip", r"premium", r"exclusive"],
}
_EMOTION_RE: Dict[str, List[re.Pattern]] = {
    k: [re.compile(p, re.IGNORECASE) for p in v]
    for k, v in _EMOTION_PATTERNS.items()
}


def _classify_hook(caption: str) -> str:
    opening = (caption or "")[:120].lower()
    for hook_type in _HOOK_PRIORITY:
        if any(p.search(opening) for p in _HOOK_RE[hook_type]):
            return hook_type
    if opening.strip().endswith("?"):
        return "question"
    return "direct"


def _detect_emotions(text: str) -> List[str]:
    lower = (text or "").lower()
    return [e for e, patterns in _EMOTION_RE.items() if any(p.search(lower) for p in patterns)]


def _extract_hook_text(caption: str, max_chars: int = 120) -> str:
    caption = (caption or "").strip()
    for sep in ["\n", ".", "!", "?"]:
        idx = caption.find(sep)
        if 0 < idx <= max_chars:
            return caption[: idx + 1].strip()
    return caption[:max_chars].strip()


def _extract_cta(caption: str) -> Optional[str]:
    lower = (caption or "").lower()
    for keywords, cta_type in [
        (["link in bio", "لينك في البايو"], "link_in_bio"),
        (["اطلب", "احجز", "اشتري", "order", "shop now", "buy now"], "buy_now"),
        (["تواصل", "كلمنا", "dm", "message", "واتساب"], "contact"),
        (["تعليق", "comment", "علق"], "comment"),
        (["شارك", "share", "tag"], "share"),
        (["تابع", "follow", "subscribe"], "follow"),
    ]:
        if any(kw in lower for kw in keywords):
            return cta_type
    return None


def _hashtag_strategy(tags: List[str]) -> str:
    combined = " ".join(t.lower() for t in tags)
    discovery = bool(re.search(r"fashion|style|ootd|outfit|موضة|ستايل|لوك", combined))
    conversion = bool(re.search(r"sale|discount|offer|خصم|عرض|تخفيض|شراء", combined))
    niche = bool(re.search(r"hijab|luxury|streetwear|skincare|حجاب|عبايات", combined))
    if conversion and discovery:
        return "mixed_conversion_discovery"
    if conversion:
        return "conversion_focused"
    if discovery and niche:
        return "discovery_niche"
    if discovery:
        return "reach_focused"
    return "organic"


def analyze_post_dna(post: Dict[str, Any]) -> Dict[str, Any]:
    """Full per-post DNA: caption + hashtag + design layers."""
    caption = post.get("caption") or ""
    tags = [t.lower() for t in HASHTAG_RE.findall(caption)]
    hook_type = _classify_hook(caption)
    hook_text = _extract_hook_text(caption)
    cta = _extract_cta(caption)
    emotions = _detect_emotions(caption)
    wc = len(caption.split())
    rhythm = "short_punchy" if wc < 30 else "medium_story" if wc <= 80 else "long_form"
    has_hook = len(hook_text) > 5
    persuasion = (
        "hook_story_cta" if has_hook and wc > 20 and cta
        else "hook_cta" if has_hook and cta
        else "hook_only" if has_hook
        else "direct_cta" if cta
        else "narrative"
    )
    return {
        "caption_dna": {
            "hook_type": hook_type,
            "hook_text": hook_text,
            "emotions": emotions,
            "cta_type": cta,
            "rhythm": rhythm,
            "word_count": wc,
            "has_emojis": bool(EMOJI_RE.search(caption)),
            "persuasion_structure": persuasion,
        },
        "hashtag_dna": {
            "hashtags": [f"#{t}" for t in tags],
            "count": len(tags),
            "strategy_type": _hashtag_strategy(tags),
        },
        "design_dna": {
            "content_type": "reel" if post.get("is_video") else "static",
            "has_location": bool(post.get("location")),
            "format": "vertical_video" if post.get("is_video") else "square_image",
        },
    }


class ContentDNAAnalyzer:
    def analyze_post(self, post: Dict[str, Any]) -> Dict[str, Any]:
        """Per-post DNA analysis (v2)."""
        return analyze_post_dna(post)

    def analyze_posts(self, posts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [analyze_post_dna(p) for p in posts]

    def top_patterns(self, posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        hook_counter: Counter = Counter()
        emotion_counter: Counter = Counter()
        cta_counter: Counter = Counter()
        for p in posts:
            dna = analyze_post_dna(p)
            hook_counter[dna["caption_dna"]["hook_type"]] += 1
            for e in dna["caption_dna"]["emotions"]:
                emotion_counter[e] += 1
            if dna["caption_dna"]["cta_type"]:
                cta_counter[dna["caption_dna"]["cta_type"]] += 1
        return {
            "dominant_hook_type": hook_counter.most_common(1)[0][0] if hook_counter else "direct",
            "hook_distribution": dict(hook_counter.most_common()),
            "top_emotions": [e for e, _ in emotion_counter.most_common(5)],
            "dominant_cta": cta_counter.most_common(1)[0][0] if cta_counter else None,
        }

    def analyze(self, posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not posts:
            return {}

        captions = [p.get("caption") or "" for p in posts]
        non_empty = [c for c in captions if c.strip()]

        all_hashtags: List[str] = []
        hashtag_counts_per_post: List[int] = []
        for c in captions:
            tags = [t.lower() for t in HASHTAG_RE.findall(c)]
            all_hashtags.extend(tags)
            hashtag_counts_per_post.append(len(tags))

        counter = Counter(all_hashtags)
        top_hashtags = [
            {"tag": f"#{tag}", "count": cnt}
            for tag, cnt in counter.most_common(20)
        ]

        avg_caption_length = round(
            sum(len(c) for c in non_empty) / max(len(non_empty), 1)
        )
        emoji_pct = round(
            sum(1 for c in captions if EMOJI_RE.search(c)) / len(captions) * 100, 1
        )
        arabic_pct = round(
            sum(1 for c in captions if ARABIC_RE.search(c)) / len(captions) * 100, 1
        )
        cta_pct = round(
            sum(1 for c in captions if any(w in c.lower() for w in _CTA_WORDS))
            / len(captions)
            * 100,
            1,
        )
        avg_hashtags = round(
            sum(hashtag_counts_per_post) / max(len(hashtag_counts_per_post), 1), 1
        )

        return {
            "avg_caption_length": avg_caption_length,
            "emoji_usage_pct": emoji_pct,
            "arabic_content_pct": arabic_pct,
            "cta_usage_pct": cta_pct,
            "avg_hashtags_per_post": avg_hashtags,
            "top_hashtags": top_hashtags,
            "primary_tone": self._detect_tone(captions),
            "signals": {
                "bilingual": arabic_pct > 20,
                "emoji_heavy": emoji_pct > 60,
                "cta_driven": cta_pct > 40,
                "hashtag_heavy": avg_hashtags > 5,
            },
        }

    @staticmethod
    def _detect_tone(captions: List[str]) -> str:
        combined = " ".join(captions).lower()
        scores = {
            tone: sum(1 for w in words if w in combined)
            for tone, words in _TONE_SIGNALS.items()
        }
        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else "lifestyle"
