"""Egypt-presence heuristic scoring."""

import re
from typing import Any, Dict, List

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]+")

DIALECT_PATTERNS = [re.compile(p) for p in [
    r"\bيلا\b", r"\bجامد\b", r"\bحلو\b", r"\bتمام\b", r"\bعندنا\b",
    r"\bبتاعنا\b", r"\bشيك\b", r"\bاوردر\b", r"\bتوصيل\b", r"\bشحن\b",
    r"\bجديد\b", r"\bاهو\b", r"\bبقى\b", r"\bمش\b", r"\bزي\b",
    r"\bمنتج\b", r"\bمتاح\b", r"\bبسعر\b", r"\bفلوس\b",
]]

EGYPT_KEYWORDS = [
    "egypt", "cairo", "alexandria", "giza", "مصر", "القاهرة",
    "الاسكندرية", "الجيزة", "شرم", "الغردقة", "heliopolis",
    "maadi", "zamalek", "nasr city", "مدينة نصر", "المعادي", " eg ",
]


class EgyptFilter:
    """Score profiles for Egyptian-brand likelihood [0,1]."""

    def __init__(self, min_score: float = 0.2):
        self.min_score = min_score

    def compute_score(self, profile: Dict[str, Any]) -> float:
        """Weights: bio=0.4, arabic=0.3, dialect=0.2, location=0.1."""
        bio = (profile.get("biography") or "").lower()
        username = (profile.get("username") or "").lower()
        location = (profile.get("location") or "").lower()
        captions = profile.get("sample_captions", []) or []

        bio_score = self._bio_score(bio + " " + username)
        arabic_score = self._arabic_score(captions)
        dialect_score = self._dialect_score(captions)
        location_score = self._location_score(location + " " + bio)

        final = (
            bio_score * 0.4
            + arabic_score * 0.3
            + dialect_score * 0.2
            + location_score * 0.1
        )
        return round(min(final, 1.0), 3)

    @staticmethod
    def _bio_score(text: str) -> float:
        hits = sum(1 for kw in EGYPT_KEYWORDS if kw in text)
        return min(hits / 2, 1.0)

    @staticmethod
    def _arabic_score(captions: List[str]) -> float:
        if not captions:
            return 0.0
        ar_count = sum(1 for c in captions if ARABIC_RE.search(c or ""))
        return ar_count / len(captions)

    @staticmethod
    def _dialect_score(captions: List[str]) -> float:
        if not captions:
            return 0.0
        combined = " ".join(captions)
        hits = sum(1 for p in DIALECT_PATTERNS if p.search(combined))
        return min(hits / max(len(DIALECT_PATTERNS) / 3, 1), 1.0)

    @staticmethod
    def _location_score(text: str) -> float:
        return 1.0 if any(kw in text for kw in EGYPT_KEYWORDS) else 0.0

    def annotate_brands(self, brands: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Add egypt_score and is_egypt fields; do NOT filter — caller decides."""
        for b in brands:
            score = self.compute_score(b)
            b["egypt_score"] = score
            b["is_egypt"] = score >= self.min_score
        return brands
