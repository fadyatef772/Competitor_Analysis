"""Repository for viral_posts."""

from typing import Any, Dict, List, Optional

from supabase import AsyncClient


class ViralPostsRepository:
    TABLE = "viral_posts"

    def __init__(self, client: AsyncClient):
        self.client = client

    async def upsert_many(self, posts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Upsert viral posts. Requires the unique constraint
        viral_posts_user_post_username_key on (user_id, post_id, username)
        which is created by v3_fixes.sql.
        """
        if not posts:
            return []
        # Remove embedding column if present (not populated yet)
        clean = [{k: v for k, v in p.items() if k != "embedding"} for p in posts]
        response = await (
            self.client.table(self.TABLE)
            .upsert(clean, on_conflict="user_id,post_id,username")
            .execute()
        )
        return response.data or []

    async def gallery(
        self,
        *,
        user_id: str,
        sort_by: str = "viral_score",
        limit: int = 30,
        offset: int = 0,
        hook_type: Optional[str] = None,
        username: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Viral posts gallery with flexible filtering."""
        valid_sorts = {"viral_score", "engagement_score", "likes", "comments_count", "posted_at"}
        sort_col = sort_by if sort_by in valid_sorts else "viral_score"
        query = (
            self.client.table(self.TABLE)
            .select(
                "id,post_id,username,caption,image_url,is_video,"
                "likes,comments_count,viral_score,engagement_score,"
                "hook_type,hook_text,why_it_worked,emotional_triggers,posted_at,category"
            )
            .eq("user_id", user_id)
            .order(sort_col, desc=True)
            .range(offset, offset + limit - 1)
        )
        if hook_type:
            query = query.eq("hook_type", hook_type)
        if username:
            query = query.eq("username", username)
        response = await query.execute()
        return response.data or []

    async def list_top(
        self,
        *,
        user_id: str,
        category: Optional[str] = None,
        hook_type: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        query = (
            self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("viral_score", desc=True)
            .range(offset, offset + limit - 1)
        )
        if category:
            query = query.eq("category", category)
        if hook_type:
            query = query.eq("hook_type", hook_type)
        response = await query.execute()
        return response.data or []

    async def hook_type_distribution(self, *, user_id: str) -> List[Dict[str, Any]]:
        """Count of posts per hook type."""
        response = await (
            self.client.table(self.TABLE)
            .select("hook_type")
            .eq("user_id", user_id)
            .execute()
        )
        from collections import Counter
        counts = Counter(
            r["hook_type"] for r in (response.data or [])
            if r.get("hook_type")
        )
        return [{"hook_type": k, "count": v} for k, v in counts.most_common()]

    async def count(self, *, user_id: str) -> int:
        response = await (
            self.client.table(self.TABLE)
            .select("id", count="exact")
            .eq("user_id", user_id)
            .execute()
        )
        return response.count or 0
