"""Repository for competitor_analyses."""

from typing import Any, Dict, List, Optional

from supabase import AsyncClient

from app.core.exceptions import NotFoundError


class CompetitorRepository:
    TABLE = "competitor_analyses"

    def __init__(self, client: AsyncClient):
        self.client = client

    async def create_or_reset(self, *, user_id: str, username: str) -> Dict[str, Any]:
        payload = {"user_id": user_id, "username": username, "status": "pending",
                   "error_message": None, "viral_score": 0, "engagement_score": 0}
        response = await (
            self.client.table(self.TABLE)
            .upsert(payload, on_conflict="user_id,username")
            .execute()
        )
        return response.data[0]

    async def get_by_username(self, user_id: str, username: str) -> Dict[str, Any]:
        response = await (
            self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .eq("username", username)
            .maybe_single()
            .execute()
        )
        if response is None or not response.data:
            raise NotFoundError(f"No analysis found for @{username}")
        return response.data

    async def list_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        response = await (
            self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("updated_at", desc=True)
            .execute()
        )
        return response.data or []

    async def update_status(
        self,
        analysis_id: str,
        *,
        status: str,
        error_message: Optional[str] = None,
    ) -> None:
        patch: Dict[str, Any] = {"status": status}
        if error_message is not None:
            patch["error_message"] = error_message
        await self.client.table(self.TABLE).update(patch).eq("id", analysis_id).execute()

    async def save_results(self, analysis_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        data["status"] = "completed"
        response = await (
            self.client.table(self.TABLE)
            .update(data)
            .eq("id", analysis_id)
            .execute()
        )
        return response.data[0] if response.data else {}

    async def delete(self, user_id: str, username: str) -> None:
        await (
            self.client.table(self.TABLE)
            .delete()
            .eq("user_id", user_id)
            .eq("username", username)
            .execute()
        )
