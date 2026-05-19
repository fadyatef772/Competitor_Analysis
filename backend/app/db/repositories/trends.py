"""Repository for trend_alerts."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from supabase import AsyncClient


class TrendsRepository:
    TABLE = "trend_alerts"

    def __init__(self, client: AsyncClient):
        self.client = client

    async def insert_deduped(
        self,
        alerts: List[Dict[str, Any]],
        dedup_window_hours: int = 48,
    ) -> List[Dict[str, Any]]:
        """
        Insert trend alerts, skipping any whose title already exists
        within the last `dedup_window_hours` for the same user.
        This prevents duplicate alerts when re-running analyses.
        """
        if not alerts:
            return []

        user_id = alerts[0].get("user_id")
        if not user_id:
            return []

        # Fetch titles already inserted in the dedup window
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=dedup_window_hours)).isoformat()
        existing_resp = await (
            self.client.table(self.TABLE)
            .select("title")
            .eq("user_id", user_id)
            .gte("detected_at", cutoff)
            .execute()
        )
        existing_titles = {r["title"].lower() for r in (existing_resp.data or [])}

        # Filter to only new alerts
        new_alerts = [
            a for a in alerts
            if a.get("title", "").lower() not in existing_titles
        ]

        if not new_alerts:
            return []

        response = await (
            self.client.table(self.TABLE)
            .insert(new_alerts)
            .execute()
        )
        return response.data or []

    async def insert_many(self, alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Raw insert (no dedup). Use insert_deduped for pipeline calls."""
        if not alerts:
            return []
        response = await (
            self.client.table(self.TABLE)
            .insert(alerts)
            .execute()
        )
        return response.data or []

    async def list_for_user(
        self,
        *,
        user_id: str,
        unread_only: bool = False,
        limit: int = 30,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        query = (
            self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("velocity_score", desc=True)
            .range(offset, offset + limit - 1)
        )
        if unread_only:
            query = query.eq("is_read", False)
        response = await query.execute()
        return response.data or []

    async def mark_read(self, *, user_id: str, alert_id: str) -> None:
        await (
            self.client.table(self.TABLE)
            .update({"is_read": True})
            .eq("id", alert_id)
            .eq("user_id", user_id)
            .execute()
        )

    async def mark_all_read(self, *, user_id: str) -> None:
        await (
            self.client.table(self.TABLE)
            .update({"is_read": True})
            .eq("user_id", user_id)
            .eq("is_read", False)
            .execute()
        )

    async def unread_count(self, *, user_id: str) -> int:
        response = await (
            self.client.table(self.TABLE)
            .select("id", count="exact")
            .eq("user_id", user_id)
            .eq("is_read", False)
            .execute()
        )
        return response.count or 0
