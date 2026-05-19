"""Repository for niche_scans."""

from typing import Any, Dict, List, Optional

from supabase import AsyncClient

from app.core.exceptions import NotFoundError


class NicheScansRepository:
    TABLE = "niche_scans"

    def __init__(self, client: AsyncClient):
        self.client = client

    async def create(
        self,
        *,
        user_id: str,
        niche: str,
        input_type: str = "keyword",
        input_value: str = "",
    ) -> Dict[str, Any]:
        response = await (
            self.client.table(self.TABLE)
            .insert({
                "user_id": user_id,
                "niche": niche,
                "input_type": input_type,
                "input_value": input_value,
                "status": "pending",
            })
            .execute()
        )
        return response.data[0] if response.data else {}

    async def get(self, scan_id: str, user_id: str) -> Dict[str, Any]:
        response = await (
            self.client.table(self.TABLE)
            .select("*")
            .eq("id", scan_id)
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )
        if not response or not response.data:
            raise NotFoundError("Niche scan not found")
        return response.data

    async def update_status(
        self,
        scan_id: str,
        *,
        status: str,
        progress: int = 0,
        error_message: Optional[str] = None,
    ) -> None:
        patch: Dict[str, Any] = {"status": status, "progress": progress}
        if error_message is not None:
            patch["error_message"] = error_message
        if status in ("pending", "scanning"):
            from datetime import datetime, timezone
            patch["started_at"] = datetime.now(timezone.utc).isoformat()
        if status == "completed":
            from datetime import datetime, timezone
            patch["completed_at"] = datetime.now(timezone.utc).isoformat()
        await (
            self.client.table(self.TABLE)
            .update(patch)
            .eq("id", scan_id)
            .execute()
        )

    async def save_results(self, scan_id: str, results: Dict[str, Any]) -> Dict[str, Any]:
        results["status"] = "completed"
        response = await (
            self.client.table(self.TABLE)
            .update(results)
            .eq("id", scan_id)
            .execute()
        )
        return response.data[0] if response.data else {}

    async def list_for_user(self, *, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        response = await (
            self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []
