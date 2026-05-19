"""Request/response schemas for brands."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel


class BrandResponse(BaseModel):
    id: UUID
    username: str
    full_name: Optional[str] = None
    biography: Optional[str] = None
    category: str
    followers: int = 0
    score: float = 0
    rank: Optional[int] = None
    egypt_score: float = 0
    is_egypt: bool = False
    frequency: int = 0
    total_likes: int = 0
    total_comments: int = 0
    total_engagement: int = 0
    avg_engagement_rate: float = 0
    avg_likes_per_post: float = 0
    posting_frequency: Optional[float] = None
    best_posting_day: Optional[str] = None
    best_posting_hour: Optional[str] = None
    profile_pic_url: Optional[str] = None
    sentiment_summary: Dict[str, Any] = {}
    image_analysis: Dict[str, Any] = {}
    insight: Dict[str, Any] = {}
    created_at: datetime


class TopBrandsResponse(BaseModel):
    category: str
    brands: List[BrandResponse]
    job_id: Optional[UUID] = None


class MarketOverviewResponse(BaseModel):
    category: str
    brands_analyzed: int
    avg_engagement_rate: float
    top_brand: Optional[str] = None
    top_score: Optional[float] = None
