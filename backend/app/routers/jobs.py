"""Scrape job endpoints."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from slowapi import Limiter
from slowapi.util import get_remote_address
from supabase import AsyncClient

from app.core.config import get_settings
from app.core.exceptions import ConflictError
from app.db.repositories.jobs import JobsRepository
from app.dependencies.auth import CurrentUser, get_current_user, get_user_db
from app.schemas.jobs import (
    CreateJobRequest,
    JobListResponse,
    JobResponse,
)
from app.services.pipeline import run_pipeline

router = APIRouter(prefix="/api/jobs", tags=["jobs"])
limiter = Limiter(key_func=get_remote_address)


@router.post("", response_model=JobResponse, status_code=201)
async def create_job(
    request: CreateJobRequest,
    background_tasks: BackgroundTasks,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
) -> JobResponse:
    """Submit a new scrape job. Returns immediately; pipeline runs async."""
    settings = get_settings()
    repo = JobsRepository(db)

    # Cooldown — only allow one scrape per user per N hours
    if await repo.user_has_recent_job(user.id, settings.user_scrape_cooldown_hours):
        raise ConflictError(
            f"You already have a job in the last {settings.user_scrape_cooldown_hours}h. "
            "Please wait before submitting another."
        )

    hashtags = request.hashtags or (
        settings.default_hashtags_men if request.category == "men"
        else settings.default_hashtags_women
    )

    job = await repo.create(
        user_id=user.id,
        category=request.category,
        hashtags=hashtags,
    )

    # BackgroundTasks runs inside the same FastAPI process. For production
    # scale, swap this for ARQ / Celery — same call signature, different runner.
    background_tasks.add_task(run_pipeline, job["id"], user.id)

    return JobResponse.model_validate(job)


@router.get("", response_model=JobListResponse)
async def list_jobs(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> JobListResponse:
    """List the current user's scrape jobs (most recent first)."""
    repo = JobsRepository(db)
    jobs = await repo.list_for_user(user.id, limit=limit, offset=offset)
    return JobListResponse(
        jobs=[JobResponse.model_validate(j) for j in jobs],
        total=len(jobs),
    )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
) -> JobResponse:
    """Get a single job's status. Used for polling."""
    repo = JobsRepository(db)
    job = await repo.get(job_id)
    return JobResponse.model_validate(job)


@router.delete("/{job_id}", status_code=204)
async def delete_job(
    job_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
) -> None:
    repo = JobsRepository(db)
    await repo.delete(job_id)
