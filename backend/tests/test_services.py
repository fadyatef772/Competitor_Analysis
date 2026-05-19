"""Smoke tests for pure-Python services (no external IO)."""

import pytest

from app.services.analysis.ranker import BrandRanker
from app.services.analysis.sentiment import SentimentAnalyzer
from app.services.scraping.egypt_filter import EgyptFilter


def test_brand_ranker_basic():
    posts = [
        {"username": "a", "likes": 500, "comments_count": 20},
        {"username": "a", "likes": 800, "comments_count": 30},
        {"username": "b", "likes": 300, "comments_count": 10},
        {"username": "c", "likes": 1200, "comments_count": 50},
    ]
    ranker = BrandRanker(top_n=3)
    top = ranker.get_top_brands(posts)
    assert top[0]["username"] == "a"
    assert top[0]["score"] == 100.0
    assert len(top) == 3


def test_egypt_filter_positive():
    ef = EgyptFilter()
    score = ef.compute_score({
        "username": "cairo_style",
        "biography": "Fashion in Cairo Egypt",
        "sample_captions": ["جامد جداً", "حلو موت"],
        "location": "Cairo",
    })
    assert score > 0.5


def test_egypt_filter_negative():
    ef = EgyptFilter()
    score = ef.compute_score({
        "username": "global_brand",
        "biography": "Worldwide shipping",
        "sample_captions": ["New collection"],
        "location": None,
    })
    assert score < 0.2


def test_sentiment_arabic():
    sa = SentimentAnalyzer()
    result = sa.analyze_text("جميل جداً")
    assert result["label"] == "positive"
    assert result["language"] == "ar"


def test_sentiment_arabic_negative():
    sa = SentimentAnalyzer()
    result = sa.analyze_text("وحش جداً")
    assert result["label"] == "negative"
