"""Repository for brands."""

from typing import Any, Dict, List, Optional

from supabase import AsyncClient

from app.core.exceptions import NotFoundError


class BrandsRepository:
    TABLE = "brands"

    def __init__(self, client: AsyncClient):
        self.client = client

    async def upsert_many(self, brands: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Bulk insert; relies on (user_id, job_id, username) unique constraint."""
        if not brands:
            return []
        response = (
            await self.client.table(self.TABLE)
            .upsert(brands, on_conflict="user_id,job_id,username")
            .execute()
        )
        return response.data or []

    async def list_top(
        self,
        *,
        user_id: str,
        category: Optional[str] = None,
        job_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        query = (
            self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("score", desc=True)
            .limit(limit)
        )
        if category:
            query = query.eq("category", category)
        if job_id:
            query = query.eq("job_id", job_id)

        response = await query.execute()
        return response.data or []

    async def get_by_username(
        self, *, user_id: str, username: str, job_id: Optional[str] = None
    ) -> Dict[str, Any]:
        query = (
            self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .eq("username", username)
        )
        if job_id:
            query = query.eq("job_id", job_id)
        query = query.order("created_at", desc=True).limit(1)

        response = await query.execute()
        if not response.data:
            raise NotFoundError(f"Brand @{username} not found")
        return response.data[0]

    async def market_overview(
        self, *, user_id: str, category: str, job_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Aggregate stats across the top brands for a category."""
        brands = await self.list_top(
            user_id=user_id, category=category, job_id=job_id, limit=20
        )
        if not brands:
            return {
                "category": category,
                "brands_analyzed": 0,
                "avg_engagement_rate": 0,
                "top_brand": None,
            }

        avg_eng = sum(b.get("avg_engagement_rate", 0) or 0 for b in brands) / len(brands)
        return {
            "category": category,
            "brands_analyzed": len(brands),
            "avg_engagement_rate": round(avg_eng, 4),
            "top_brand": brands[0]["username"],
            "top_score": float(brands[0].get("score", 0)),
        }
