"""Repository for saved_collections and collection_items."""

from typing import Any, Dict, List, Optional

from supabase import AsyncClient

from app.core.exceptions import NotFoundError


class CollectionsRepository:
    COLLECTIONS_TABLE = "saved_collections"
    ITEMS_TABLE = "collection_items"

    def __init__(self, client: AsyncClient):
        self.client = client

    # ── Collections ───────────────────────────────────────────────────────

    async def create_collection(
        self, *, user_id: str, name: str, description: str = "", color: str = "#6366f1"
    ) -> Dict[str, Any]:
        response = await (
            self.client.table(self.COLLECTIONS_TABLE)
            .insert({"user_id": user_id, "name": name, "description": description, "color": color})
            .execute()
        )
        return response.data[0] if response.data else {}

    async def list_collections(self, *, user_id: str) -> List[Dict[str, Any]]:
        response = await (
            self.client.table(self.COLLECTIONS_TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return response.data or []

    async def get_collection(self, *, user_id: str, collection_id: str) -> Dict[str, Any]:
        response = await (
            self.client.table(self.COLLECTIONS_TABLE)
            .select("*")
            .eq("user_id", user_id)
            .eq("id", collection_id)
            .maybe_single()
            .execute()
        )
        if not response or not response.data:
            raise NotFoundError("Collection not found")
        return response.data

    async def delete_collection(self, *, user_id: str, collection_id: str) -> None:
        await (
            self.client.table(self.COLLECTIONS_TABLE)
            .delete()
            .eq("user_id", user_id)
            .eq("id", collection_id)
            .execute()
        )

    async def _update_item_count(self, collection_id: str) -> None:
        count_resp = await (
            self.client.table(self.ITEMS_TABLE)
            .select("id", count="exact")
            .eq("collection_id", collection_id)
            .execute()
        )
        count = count_resp.count or 0
        await (
            self.client.table(self.COLLECTIONS_TABLE)
            .update({"item_count": count})
            .eq("id", collection_id)
            .execute()
        )

    # ── Collection items ──────────────────────────────────────────────────

    async def add_item(
        self,
        *,
        user_id: str,
        collection_id: str,
        item_type: str,
        viral_post_id: Optional[str] = None,
        hook_id: Optional[str] = None,
        item_preview: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
        notes: str = "",
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "user_id": user_id,
            "collection_id": collection_id,
            "item_type": item_type,
            "item_preview": item_preview or {},
            "tags": tags or [],
            "notes": notes,
        }
        if viral_post_id:
            payload["viral_post_id"] = viral_post_id
        if hook_id:
            payload["hook_id"] = hook_id
        response = await (
            self.client.table(self.ITEMS_TABLE)
            .upsert(payload)
            .execute()
        )
        await self._update_item_count(collection_id)
        return response.data[0] if response.data else {}

    async def list_items(
        self, *, user_id: str, collection_id: str
    ) -> List[Dict[str, Any]]:
        response = await (
            self.client.table(self.ITEMS_TABLE)
            .select("*")
            .eq("user_id", user_id)
            .eq("collection_id", collection_id)
            .order("created_at", desc=True)
            .execute()
        )
        return response.data or []

    async def remove_item(
        self, *, user_id: str, item_id: str, collection_id: str
    ) -> None:
        await (
            self.client.table(self.ITEMS_TABLE)
            .delete()
            .eq("user_id", user_id)
            .eq("id", item_id)
            .execute()
        )
        await self._update_item_count(collection_id)
