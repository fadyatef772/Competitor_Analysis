"""Repository for scrape_jobs."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from supabase import AsyncClient

from app.core.exceptions import ConflictError, NotFoundError


class JobsRepository:
    """Encapsulates all scrape_jobs DB access."""

    TABLE = "scrape_jobs"

    def __init__(self, client: AsyncClient):
        self.client = client

    async def create(
        self,
        *,
        user_id: str,
        category: str,
        hashtags: List[str],
    ) -> Dict[str, Any]:
        payload = {
            "user_id": user_id,
            "category": category,
            "hashtags": hashtags,
            "status": "pending",
            "progress": 0,
        }
        response = await self.client.table(self.TABLE).insert(payload).execute()
        if not response.data:
            raise ConflictError("Failed to create job")
        return response.data[0]

    async def get(self, job_id: str) -> Dict[str, Any]:
        response = (
            await self.client.table(self.TABLE)
            .select("*")
            .eq("id", job_id)
            .maybe_single()
            .execute()
        )
        if response is None or not response.data:
            raise NotFoundError(f"Job {job_id} not found")
        return response.data

    async def list_for_user(
        self, user_id: str, limit: int = 20, offset: int = 0
    ) -> List[Dict[str, Any]]:
        response = (
            await self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        return response.data or []

    async def update_status(
        self,
        job_id: str,
        *,
        status: Optional[str] = None,
        progress: Optional[int] = None,
        error_message: Optional[str] = None,
    ) -> Dict[str, Any]:
        update: Dict[str, Any] = {}
        if status is not None:
            update["status"] = status
            if status == "scraping_hashtags" and progress is None:
                update["started_at"] = datetime.now(timezone.utc).isoformat()
            if status in ("completed", "failed", "cancelled"):
                update["completed_at"] = datetime.now(timezone.utc).isoformat()
        if progress is not None:
            update["progress"] = progress
        if error_message is not None:
            update["error_message"] = error_message

        response = (
            await self.client.table(self.TABLE)
            .update(update)
            .eq("id", job_id)
            .execute()
        )
        return response.data[0] if response.data else {}

    async def latest_for_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        response = (
            await self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        return response.data[0] if response.data else None

    async def user_has_recent_job(self, user_id: str, hours: int) -> bool:
        """Return True if user has a job created within the last N hours."""
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        response = (
            await self.client.table(self.TABLE)
            .select("id")
            .eq("user_id", user_id)
            .gte("created_at", cutoff)
            .limit(1)
            .execute()
        )
        return bool(response.data)

    async def delete(self, job_id: str) -> None:
        await self.client.table(self.TABLE).delete().eq("id", job_id).execute()
