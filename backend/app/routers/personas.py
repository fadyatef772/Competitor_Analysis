"""Audience persona API."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from supabase import AsyncClient

from app.core.exceptions import NotFoundError
from app.db.repositories.competitor import CompetitorRepository
from app.db.repositories.personas import PersonasRepository
from app.db.repositories.posts import PostsRepository
from app.dependencies.auth import CurrentUser, get_current_user, get_user_db
from app.services.intelligence.persona_extractor import PersonaExtractor

router = APIRouter(prefix="/api/personas", tags=["personas"])


@router.get("")
async def list_personas(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
    limit: int = Query(50, ge=1, le=200),
):
    """List all audience personas for the user, ordered newest first."""
    repo = PersonasRepository(db)
    personas = await repo.list_for_user(user_id=user.id, limit=limit)
    return {"personas": personas, "total": len(personas)}


@router.post("/competitor/{username}/extract", status_code=202)
async def extract_persona_for_competitor(
    username: str,
    background_tasks: BackgroundTasks,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    """
    Trigger (re-)extraction of audience persona for an already-analyzed
    competitor. Returns immediately; extraction runs in the background.

    Requires the competitor to have been analyzed first via POST /api/competitor.
    """
    clean_username = username.lstrip("@").lower().strip()

    # Quick pre-flight: does this competitor exist?
    comp_repo = CompetitorRepository(db)
    try:
        competitor = await comp_repo.get_by_username(user.id, clean_username)
    except Exception:
        raise NotFoundError(
            f"No analysis found for @{clean_username}. "
            "Run a competitor analysis first via the Competitor Intel page."
        )

    async def _run(competitor_id: str, competitor_username: str, user_id: str, followers: int) -> None:
        from app.core.logging import get_logger
        from app.db.supabase_client import get_service_client

        log = get_logger("personas.extract")
        service_client = await get_service_client()

        try:
            # Fetch stored comments from the posts table
            posts_repo = PostsRepository(service_client)
            posts = await posts_repo.get_posts_with_comments(
                user_id=user_id,
                username=competitor_username,
                limit=100,
            )

            # Flatten comments
            all_comments = []
            for p in posts:
                for c in (p.get("comments") or []):
                    text = (c.get("text") or "").strip()
                    if text:
                        all_comments.append({"text": text})

            # If we have no scraped comments, try to pull from competitor_analyses blob
            if not all_comments:
                comp_repo_svc = CompetitorRepository(service_client)
                try:
                    comp = await comp_repo_svc.get_by_username(user_id, competitor_username)
                    ai_insights = comp.get("ai_insights") or {}
                    stored_persona = ai_insights.get("audience_persona")
                    if stored_persona and stored_persona.get("persona_name"):
                        # We already have a persona stored in the analysis blob; persist it
                        personas_repo = PersonasRepository(service_client)
                        stored_persona["user_id"] = user_id
                        stored_persona["competitor_id"] = competitor_id
                        await personas_repo.upsert_for_competitor(competitor_id, stored_persona)
                        log.info("persona_from_blob_saved", username=competitor_username)
                        return
                except Exception:
                    pass

            extractor = PersonaExtractor()
            persona_data = await extractor.extract_persona(
                brand={"username": competitor_username, "followers": followers},
                comments=all_comments,
            )

            if persona_data.get("persona_name"):
                persona_data["user_id"] = user_id
                personas_repo = PersonasRepository(service_client)
                await personas_repo.upsert_for_competitor(competitor_id, persona_data)
                log.info("persona_extracted_and_saved", username=competitor_username)

        except Exception as e:
            log.error("persona_extraction_failed", error=str(e), username=competitor_username)

    background_tasks.add_task(
        _run,
        competitor["id"],
        clean_username,
        user.id,
        competitor.get("followers", 0),
    )
    return {"status": "extracting", "username": clean_username}


@router.get("/competitor/{username}")
async def get_personas_for_competitor(
    username: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    """Get all extracted personas for a specific competitor username."""
    clean = username.lstrip("@").lower().strip()
    comp_repo = CompetitorRepository(db)
    try:
        competitor = await comp_repo.get_by_username(user.id, clean)
    except Exception:
        raise NotFoundError(f"No analysis found for @{clean}")
    personas_repo = PersonasRepository(db)
    personas = await personas_repo.list_for_competitor(
        user_id=user.id, competitor_id=competitor["id"]
    )
    return {"username": clean, "personas": personas, "total": len(personas)}
