"""Request/response schemas for scrape jobs."""

from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

JobStatus = Literal[
    "pending", "scraping_hashtags", "ranking", "filtering",
    "deep_scraping", "analyzing", "completed", "failed", "cancelled",
]
Category = Literal["men", "women"]


class CreateJobRequest(BaseModel):
    category: Category
    hashtags: Optional[List[str]] = Field(
        default=None,
        description="Override default hashtags. Strip # if provided.",
    )

    @field_validator("hashtags")
    @classmethod
    def _clean_hashtags(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return None
        cleaned = [tag.strip().lstrip("#") for tag in v if tag and tag.strip()]
        if not cleaned:
            return None
        return cleaned


class JobResponse(BaseModel):
    id: UUID
    user_id: UUID
    category: Category
    hashtags: List[str]
    status: JobStatus
    progress: int
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class JobListResponse(BaseModel):
    jobs: List[JobResponse]
    total: int
