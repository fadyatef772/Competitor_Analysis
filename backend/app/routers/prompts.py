"""AI Prompt generation router — POST /api/prompts/generate"""
from __future__ import annotations

from typing import Annotated, List

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.dependencies.auth import CurrentUser, get_current_user
from app.services.prompts.generator import PromptGenerator

logger = get_logger("prompts_router")
router = APIRouter(prefix="/api/prompts", tags=["prompts"])

_generator = PromptGenerator()


class GeneratePromptsRequest(BaseModel):
    caption: str = Field(default="", max_length=2200)
    hook_type: str = Field(default="direct")
    hook_text: str = Field(default="", max_length=200)
    emotional_triggers: List[str] = Field(default_factory=list)
    why_it_worked: str = Field(default="", max_length=500)
    username: str = Field(default="", max_length=100)
    niche: str = Field(default="fashion", max_length=100)
    viral_score: float = Field(default=0.0)


class GeneratePromptsResponse(BaseModel):
    image_prompt: str
    caption_prompt: str
    recreation_prompt: str
    campaign_prompt: str


@router.post("/generate", response_model=GeneratePromptsResponse)
async def generate_prompts(
    body: GeneratePromptsRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
):
    """Generate AI content prompts from a viral post's DNA."""
    result = await _generator.generate(
        caption=body.caption,
        hook_type=body.hook_type,
        hook_text=body.hook_text,
        emotional_triggers=body.emotional_triggers,
        why_it_worked=body.why_it_worked,
        username=body.username,
        niche=body.niche,
        viral_score=body.viral_score,
    )
    return GeneratePromptsResponse(**result)
