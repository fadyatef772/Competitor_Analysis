"""Multi-language sentiment analysis (Arabic lexicon + English VADER)."""

import re
from typing import Any, Dict, List, Tuple

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]+")

ARABIC_POSITIVE = {
    "جميل", "رائع", "حلو", "ممتاز", "عالي", "أحسن", "اتجنن", "كتير",
    "جامد", "حلوة", "تمام", "ممتازة", "شيك", "روعة", "حياتي",
    "تحفة", "محتاجه", "بحبه", "اشتريت", "اعجبني", "استلمت", "نظيف",
    "فخم", "عاجبني", "مبسوطة",
}
ARABIC_NEGATIVE = {
    "وحش", "سيء", "خرا", "قمامة", "غالي", "بطيء", "تأخر", "مزيف",
    "زبالة", "خسارة",
}


def _load_vader():
    try:
        from nltk.sentiment.vader import SentimentIntensityAnalyzer
        import nltk
        try:
            nltk.data.find("sentiment/vader_lexicon.zip")
        except LookupError:
            nltk.download("vader_lexicon", quiet=True)
        return SentimentIntensityAnalyzer()
    except Exception:
        return None


def _load_langdetect():
    try:
        from langdetect import detect
        return detect
    except ImportError:
        return None


class SentimentAnalyzer:
    def __init__(self):
        self._vader = None
        self._vader_loaded = False
        self._detect_lang = _load_langdetect()

    @property
    def vader(self):
        if not self._vader_loaded:
            self._vader = _load_vader()
            self._vader_loaded = True
        return self._vader

    def detect_language(self, text: str) -> str:
        if ARABIC_RE.search(text):
            return "ar"
        if self._detect_lang:
            try:
                return self._detect_lang(text)
            except Exception:
                pass
        return "en"

    def analyze_text(self, text: str) -> Dict[str, Any]:
        if not text or not text.strip():
            return {"label": "neutral", "score": 0.0, "language": "unknown"}
        lang = self.detect_language(text)
        if lang == "ar":
            return self._arabic(text, lang)
        return self._english(text, lang)

    @staticmethod
    def _arabic(text: str, lang: str) -> Dict[str, Any]:
        words = set(text.split())
        pos = len(words & ARABIC_POSITIVE)
        neg = len(words & ARABIC_NEGATIVE)
        if pos > neg:
            return {"label": "positive", "score": min(pos * 0.3, 1.0), "language": lang}
        if neg > pos:
            return {"label": "negative", "score": max(-neg * 0.3, -1.0), "language": lang}
        return {"label": "neutral", "score": 0.0, "language": lang}

    def _english(self, text: str, lang: str) -> Dict[str, Any]:
        if self.vader:
            scores = self.vader.polarity_scores(text)
            c = scores["compound"]
            label = "positive" if c >= 0.05 else "negative" if c <= -0.05 else "neutral"
            return {"label": label, "score": round(c, 3), "language": lang}

        text_lower = text.lower()
        pos_words = {"love", "great", "amazing", "beautiful", "perfect", "nice", "good"}
        neg_words = {"hate", "bad", "terrible", "awful", "ugly", "worst", "poor"}
        words = set(text_lower.split())
        if words & pos_words:
            return {"label": "positive", "score": 0.5, "language": lang}
        if words & neg_words:
            return {"label": "negative", "score": -0.5, "language": lang}
        return {"label": "neutral", "score": 0.0, "language": lang}

    def analyze_comments(
        self, comments: List[Dict[str, Any]]
    ) -> Tuple[List[Dict], Dict[str, Any]]:
        annotated = []
        totals = {"positive": 0, "negative": 0, "neutral": 0}
        for c in comments:
            result = self.analyze_text(c.get("text", ""))
            annotated.append({**c, "sentiment": result["label"], "sentiment_score": result["score"]})
            totals[result["label"]] += 1

        total = sum(totals.values()) or 1
        return annotated, {
            "total_comments": total,
            "positive": totals["positive"],
            "negative": totals["negative"],
            "neutral": totals["neutral"],
            "positive_pct": round(totals["positive"] / total * 100, 1),
            "negative_pct": round(totals["negative"] / total * 100, 1),
            "neutral_pct": round(totals["neutral"] / total * 100, 1),
            "dominant_sentiment": max(totals, key=totals.get),
        }

    def analyze_brand_comments(self, posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        all_comments = []
        for p in posts:
            all_comments.extend(p.get("comments", []) or [])
        if not all_comments:
            return {
                "total_comments": 0, "positive": 0, "negative": 0, "neutral": 0,
                "positive_pct": 0, "negative_pct": 0, "neutral_pct": 0,
                "dominant_sentiment": "neutral",
            }
        _, summary = self.analyze_comments(all_comments)
        return summary
