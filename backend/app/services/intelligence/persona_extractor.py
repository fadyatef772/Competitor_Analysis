"""
Audience Persona Extractor.

Analyzes competitor comments to build audience persona archetypes:
  - Emotional behavior
  - Buying motivations
  - Pain points
  - Language patterns
  - Demographic indicators

Uses Arabic NLP (VADER-like scoring) + Claude Sonnet for LLM synthesis.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.services.llm_client import LLMClient

logger = get_logger("persona_extractor")

# Egyptian Arabic buying signal lexicon
_BUYING_SIGNALS = [
    "اشتريت", "طلبت", "جربت", "هشتري", "عايزه", "محتاجه", "كم السعر",
    "فين تقدر", "ايه السعر", "واتساب", "للطلب", "بكام", "price", "how much",
    "where to buy", "order",
]
_COMPLAINT_SIGNALS = [
    "غالي", "تأخر", "وحش", "سيء", "خرا", "مزيف", "مش بيرد", "خداع",
    "expensive", "slow", "bad quality", "fake", "no response",
]
_ASPIRATION_SIGNALS = [
    "حلم", "هدف", "انبسطت", "تمنيت", "مميزة", "فخورة", "جميل",
    "beautiful", "stunning", "love", "amazing", "goals",
]
_QUESTION_SIGNALS = [
    "?", "؟", "ازاي", "كيف", "امتى", "when", "how", "what",
]

ARABIC_RE = re.compile(r"[؀-ۿ]+")
DIALECT_PATTERNS = [re.compile(p) for p in [
    r"\bيلا\b", r"\bجامد\b", r"\bحلو\b", r"\bتمام\b", r"\bمش\b", r"\bزي\b",
]]


def _classify_comment_intent(text: str) -> str:
    lower = text.lower()
    if any(s in lower for s in _BUYING_SIGNALS):
        return "purchase_intent"
    if any(s in lower for s in _COMPLAINT_SIGNALS):
        return "complaint"
    if any(s in lower for s in _ASPIRATION_SIGNALS):
        return "aspiration"
    if any(s in lower for s in _QUESTION_SIGNALS):
        return "question"
    return "reaction"


def _language_pattern(text: str) -> str:
    has_arabic = bool(ARABIC_RE.search(text))
    has_dialect = any(p.search(text) for p in DIALECT_PATTERNS)
    if has_arabic and has_dialect:
        return "egyptian_arabic"
    if has_arabic:
        return "arabic"
    return "english"


class PersonaExtractor:
    def __init__(self):
        self._llm = LLMClient()

    def analyze_comments(self, comments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Rule-based comment analysis before LLM synthesis."""
        if not comments:
            return {}

        intent_counts: Counter = Counter()
        lang_counts: Counter = Counter()
        buying_signals: List[str] = []
        complaints: List[str] = []
        aspirations: List[str] = []
        questions: List[str] = []

        for c in comments:
            text = (c.get("text") or "").strip()
            if not text:
                continue
            intent = _classify_comment_intent(text)
            intent_counts[intent] += 1
            lang_counts[_language_pattern(text)] += 1
            if intent == "purchase_intent":
                buying_signals.append(text[:100])
            elif intent == "complaint":
                complaints.append(text[:100])
            elif intent == "aspiration":
                aspirations.append(text[:100])
            elif intent == "question":
                questions.append(text[:100])

        total = sum(intent_counts.values()) or 1
        return {
            "total_comments_analyzed": len(comments),
            "intent_distribution": {k: round(v / total * 100, 1) for k, v in intent_counts.most_common()},
            "language_distribution": dict(lang_counts.most_common()),
            "dominant_intent": intent_counts.most_common(1)[0][0] if intent_counts else "reaction",
            "buying_signals": buying_signals[:10],
            "complaints": complaints[:10],
            "aspirations": aspirations[:10],
            "questions": questions[:10],
        }

    async def extract_persona(
        self,
        brand: Dict[str, Any],
        comments: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Build a full audience persona using rule-based + LLM synthesis."""
        analysis = self.analyze_comments(comments)
        if not analysis:
            return self._empty_persona(brand)

        if self._llm.available and len(comments) >= 10:
            return await self._llm_persona(brand, comments[:100], analysis)
        return self._rule_based_persona(brand, analysis)

    async def _llm_persona(
        self,
        brand: Dict[str, Any],
        comments: List[Dict[str, Any]],
        analysis: Dict[str, Any],
    ) -> Dict[str, Any]:
        sample_comments = "\n".join([
            f"- {(c.get('text') or '')[:100]}"
            for c in comments[:30]
            if c.get("text")
        ])

        prompt = f"""You are an Egyptian market research expert specializing in consumer psychology.

Analyze these Instagram comments for brand @{brand.get('username', 'unknown')} and build an audience persona.

Brand Context:
- Followers: {brand.get('followers', 0):,}
- Niche: fashion / {brand.get('category', 'women')}
- Avg engagement: {brand.get('avg_engagement_rate', 0):.2f}%

Comment Analysis Summary:
- Total analyzed: {analysis['total_comments_analyzed']}
- Intent distribution: {analysis['intent_distribution']}
- Dominant language: {analysis.get('language_distribution', {})}

Sample Comments:
{sample_comments}

Build a detailed audience persona in this exact JSON format:
{{
  "persona_name": "short descriptive name (e.g., 'Ambitious Egyptian University Student')",
  "age_range": "estimated age range (e.g., '18-24')",
  "gender": "primary gender if discernible",
  "archetype": "one-word archetype (e.g., aspirational, bargain-hunter, loyalist)",
  "motivations": ["motivation 1", "motivation 2", "motivation 3"],
  "pain_points": ["pain point 1", "pain point 2"],
  "desires": ["desire 1", "desire 2", "desire 3"],
  "objections": ["common objection 1", "common objection 2"],
  "language_patterns": ["characteristic phrase or pattern 1", "pattern 2"],
  "buying_triggers": ["trigger 1", "trigger 2"],
  "dominant_sentiment": "positive/negative/mixed",
  "marketing_message": "the one message that resonates most with this persona"
}}

Focus on Egyptian market psychology. Return ONLY valid JSON."""

        try:
            import json
            text = (await self._llm.complete(prompt, tier="quality", max_tokens=600)).strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            result = json.loads(text.strip())
            result["comment_sample_count"] = len(comments)
            result["confidence_score"] = round(min(1.0, len(comments) / 50), 3)
            return result
        except Exception as e:
            logger.warning("llm_persona_failed", error=str(e))
            return self._rule_based_persona(brand, analysis)

    @staticmethod
    def _rule_based_persona(
        brand: Dict[str, Any],
        analysis: Dict[str, Any],
    ) -> Dict[str, Any]:
        category = brand.get("category", "women")
        dominant_intent = analysis.get("dominant_intent", "reaction")
        intent_dist = analysis.get("intent_distribution", {})
        purchase_pct = intent_dist.get("purchase_intent", 0)

        if purchase_pct > 30:
            archetype = "active-buyer"
            persona_name = f"Purchase-Ready Egyptian {category.title()} Shopper"
            motivations = ["Seeking specific product to buy", "Price-sensitive decision maker"]
        elif dominant_intent == "aspiration":
            archetype = "aspirational"
            persona_name = f"Aspirational Egyptian {category.title()} Fashion Lover"
            motivations = ["Seeks style inspiration", "Builds aspirational identity through fashion"]
        else:
            archetype = "engaged-follower"
            persona_name = f"Loyal Egyptian {category.title()} Fashion Follower"
            motivations = ["Community belonging", "Stays updated on trends"]

        return {
            "persona_name": persona_name,
            "age_range": "18-35",
            "gender": "female" if category == "women" else "male",
            "archetype": archetype,
            "motivations": motivations,
            "pain_points": analysis.get("complaints", [])[:3] or ["Price concerns", "Delivery time"],
            "desires": analysis.get("aspirations", [])[:3] or ["Style upgrade", "Quality products"],
            "objections": ["Price too high", "Unsure about quality"],
            "language_patterns": ["Egyptian Arabic dialect", "Emoji-heavy communication"],
            "buying_triggers": ["Social proof", "Limited-time offers", "Peer recommendations"],
            "dominant_sentiment": "positive" if intent_dist.get("aspiration", 0) > 20 else "mixed",
            "marketing_message": f"Style that speaks to the real Egyptian {category[:-1] if category.endswith('n') else category}",
            "comment_sample_count": analysis.get("total_comments_analyzed", 0),
            "confidence_score": round(min(0.6, analysis.get("total_comments_analyzed", 0) / 50), 3),
        }

    @staticmethod
    def _empty_persona(brand: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "persona_name": "Egyptian Fashion Enthusiast",
            "age_range": "18-35",
            "gender": "unknown",
            "archetype": "unknown",
            "motivations": [],
            "pain_points": [],
            "desires": [],
            "objections": [],
            "language_patterns": [],
            "buying_triggers": [],
            "dominant_sentiment": "neutral",
            "marketing_message": "",
            "comment_sample_count": 0,
            "confidence_score": 0.0,
        }
