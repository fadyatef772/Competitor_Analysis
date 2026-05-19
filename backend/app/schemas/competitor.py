"""Schemas for competitor analysis endpoints."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, field_validator


class AnalyzeRequest(BaseModel):
    username: str

    @field_validator("username")
    @classmethod
    def clean_username(cls, v: str) -> str:
        v = v.strip().lstrip("@")
        if "/" in v:
            v = v.rstrip("/").rsplit("/", 1)[-1]
        if not v:
            raise ValueError("Username cannot be empty")
        return v.lower()


class CompetitorAnalysisResponse(BaseModel):
    id: UUID
    user_id: UUID
    username: str
    status: str
    full_name: Optional[str] = None
    biography: Optional[str] = None
    followers: int = 0
    following: int = 0
    post_count: int = 0
    profile_pic_url: Optional[str] = None
    is_private: bool = False
    is_business: bool = False
    viral_score: float = 0
    engagement_score: float = 0
    avg_engagement_rate: float = 0
    avg_likes: float = 0
    avg_comments: float = 0
    posting_frequency_days: Optional[float] = None
    best_posting_day: Optional[str] = None
    best_posting_hour: Optional[str] = None
    top_hashtags: List[Dict[str, Any]] = []
    viral_posts: List[Dict[str, Any]] = []
    content_dna: Dict[str, Any] = {}
    ai_insights: Dict[str, Any] = {}
    error_message: Optional[str] = None
    scraped_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class CompetitorListResponse(BaseModel):
    analyses: List[CompetitorAnalysisResponse]
    total: int
