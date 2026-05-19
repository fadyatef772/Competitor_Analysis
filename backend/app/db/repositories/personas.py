"""Repository for audience_personas."""

from typing import Any, Dict, List, Optional

from supabase import AsyncClient

from app.core.exceptions import NotFoundError


class PersonasRepository:
    TABLE = "audience_personas"

    # All columns the application writes/reads (excludes embedding)
    _COLS = (
        "id,user_id,brand_id,competitor_id,persona_name,age_range,gender,archetype,"
        "motivations,pain_points,desires,objections,language_patterns,buying_triggers,"
        "dominant_sentiment,comment_sample_count,confidence_score,marketing_message,"
        "created_at,updated_at"
    )

    def __init__(self, client: AsyncClient):
        self.client = client

    async def upsert(self, persona: Dict[str, Any]) -> Dict[str, Any]:
        clean = {k: v for k, v in persona.items() if k != "embedding"}
        response = await (
            self.client.table(self.TABLE)
            .upsert(clean)
            .execute()
        )
        return response.data[0] if response.data else {}

    async def upsert_for_competitor(
        self, competitor_id: str, persona: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Upsert a persona for a specific competitor analysis.
        Deletes the previous persona for this competitor before inserting
        so we always have exactly one current persona per competitor.
        """
        # Delete old persona for this competitor (re-run case)
        await (
            self.client.table(self.TABLE)
            .delete()
            .eq("competitor_id", competitor_id)
            .execute()
        )
        clean = {k: v for k, v in persona.items() if k != "embedding"}
        clean["competitor_id"] = competitor_id
        response = await (
            self.client.table(self.TABLE)
            .insert(clean)
            .execute()
        )
        return response.data[0] if response.data else {}

    async def list_for_brand(
        self, *, user_id: str, brand_id: str
    ) -> List[Dict[str, Any]]:
        response = await (
            self.client.table(self.TABLE)
            .select(self._COLS)
            .eq("user_id", user_id)
            .eq("brand_id", brand_id)
            .order("confidence_score", desc=True)
            .execute()
        )
        return response.data or []

    async def list_for_competitor(
        self, *, user_id: str, competitor_id: str
    ) -> List[Dict[str, Any]]:
        response = await (
            self.client.table(self.TABLE)
            .select(self._COLS)
            .eq("user_id", user_id)
            .eq("competitor_id", competitor_id)
            .execute()
        )
        return response.data or []

    async def list_for_user(
        self, *, user_id: str, limit: int = 50
    ) -> List[Dict[str, Any]]:
        response = await (
            self.client.table(self.TABLE)
            .select(self._COLS)
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []
