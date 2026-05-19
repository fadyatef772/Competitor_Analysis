"""Competitor analysis endpoints."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends
from supabase import AsyncClient

from app.db.repositories.competitor import CompetitorRepository
from app.dependencies.auth import CurrentUser, get_current_user, get_user_db
from app.schemas.competitor import (
    AnalyzeRequest,
    CompetitorAnalysisResponse,
    CompetitorListResponse,
)
from app.services.competitor_pipeline import run_competitor_analysis

router = APIRouter(prefix="/api/competitor", tags=["competitor"])


@router.post("", response_model=CompetitorAnalysisResponse, status_code=201)
async def start_analysis(
    request: AnalyzeRequest,
    background_tasks: BackgroundTasks,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
) -> CompetitorAnalysisResponse:
    """Start (or restart) a competitor analysis for the given Instagram username."""
    repo = CompetitorRepository(db)
    analysis = await repo.create_or_reset(user_id=user.id, username=request.username)
    background_tasks.add_task(
        run_competitor_analysis, analysis["id"], request.username, user.id
    )
    return CompetitorAnalysisResponse.model_validate(analysis)


@router.get("", response_model=CompetitorListResponse)
async def list_analyses(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
) -> CompetitorListResponse:
    repo = CompetitorRepository(db)
    items = await repo.list_for_user(user.id)
    analyses = [CompetitorAnalysisResponse.model_validate(i) for i in items]
    return CompetitorListResponse(analyses=analyses, total=len(analyses))


@router.get("/{username}", response_model=CompetitorAnalysisResponse)
async def get_analysis(
    username: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
) -> CompetitorAnalysisResponse:
    repo = CompetitorRepository(db)
    item = await repo.get_by_username(user.id, username.lower().lstrip("@"))
    return CompetitorAnalysisResponse.model_validate(item)


@router.delete("/{username}", status_code=204)
async def delete_analysis(
    username: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
) -> None:
    repo = CompetitorRepository(db)
    await repo.delete(user.id, username.lower().lstrip("@"))
