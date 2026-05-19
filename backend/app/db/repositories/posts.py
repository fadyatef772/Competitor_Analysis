"""Repository for posts and comments."""

from typing import Any, Dict, List, Optional

from supabase import AsyncClient


class PostsRepository:
    TABLE_POSTS = "posts"
    TABLE_COMMENTS = "comments"

    def __init__(self, client: AsyncClient):
        self.client = client

    async def upsert_posts(self, posts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not posts:
            return []
        response = (
            await self.client.table(self.TABLE_POSTS)
            .upsert(posts, on_conflict="brand_id,post_id")
            .execute()
        )
        return response.data or []

    async def list_for_brand(
        self, *, user_id: str, brand_id: str, limit: int = 30
    ) -> List[Dict[str, Any]]:
        response = (
            await self.client.table(self.TABLE_POSTS)
            .select("*")
            .eq("user_id", user_id)
            .eq("brand_id", brand_id)
            .order("posted_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def insert_comments(self, comments: List[Dict[str, Any]]) -> int:
        if not comments:
            return 0
        # Comments don't have a natural unique key — just insert.
        response = await self.client.table(self.TABLE_COMMENTS).insert(comments).execute()
        return len(response.data or [])

    async def get_posts_with_comments(
        self, *, user_id: str, username: str, limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Fetch posts for a username, then attach their comments."""
        posts_resp = await (
            self.client.table(self.TABLE_POSTS)
            .select("*")
            .eq("user_id", user_id)
            .eq("username", username)
            .order("posted_at", desc=True)
            .limit(limit)
            .execute()
        )
        posts = posts_resp.data or []
        if not posts:
            return []
        post_ids = [p["id"] for p in posts]
        comments_resp = await (
            self.client.table(self.TABLE_COMMENTS)
            .select("*")
            .in_("post_id", post_ids)
            .execute()
        )
        comments_by_post: Dict[str, List[Dict]] = {}
        for c in (comments_resp.data or []):
            comments_by_post.setdefault(c["post_id"], []).append(c)
        for p in posts:
            p["comments"] = comments_by_post.get(p["id"], [])
        return posts
