"""Repository for hook_library."""

from typing import Any, Dict, List, Optional

from supabase import AsyncClient


class HooksRepository:
    TABLE = "hook_library"

    def __init__(self, client: AsyncClient):
        self.client = client

    async def upsert_many(self, hooks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Upsert hooks, deduplicating on (user_id, dedup_key).
        Requires hook_library_user_dedup_key unique constraint from v3_fixes.sql.
        Each hook dict MUST include a 'dedup_key' field (hook_text[:200]).
        On conflict: update engagement rate and virality signal to the latest values.
        """
        if not hooks:
            return []
        # Ensure dedup_key is set; strip embedding
        clean = []
        for h in hooks:
            row = {k: v for k, v in h.items() if k != "embedding"}
            if not row.get("dedup_key"):
                row["dedup_key"] = (row.get("hook_text") or "")[:200]
            clean.append(row)

        response = await (
            self.client.table(self.TABLE)
            .upsert(
                clean,
                on_conflict="user_id,dedup_key",
                # On conflict bump the performance signals
                ignore_duplicates=False,
            )
            .execute()
        )
        return response.data or []

    async def upsert(self, hook: Dict[str, Any]) -> Dict[str, Any]:
        return (await self.upsert_many([hook]))[0] if hook else {}

    async def list_hooks(
        self,
        *,
        user_id: str,
        hook_type: Optional[str] = None,
        niche: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        query = (
            self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("virality_signal", desc=True)
            .range(offset, offset + limit - 1)
        )
        if hook_type:
            query = query.eq("hook_type", hook_type)
        if niche:
            query = query.eq("niche", niche)
        response = await query.execute()
        return response.data or []

    async def top_by_type(
        self, *, user_id: str, limit_per_type: int = 3
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Return top hooks grouped by type, ordered by virality_signal."""
        response = await (
            self.client.table(self.TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("virality_signal", desc=True)
            .limit(200)
            .execute()
        )
        result: Dict[str, List[Dict[str, Any]]] = {}
        for row in (response.data or []):
            t = row.get("hook_type", "direct")
            if t not in result:
                result[t] = []
            if len(result[t]) < limit_per_type:
                result[t].append(row)
        return result

    async def update_variations(self, hook_id: str, variations: List[str]) -> None:
        await (
            self.client.table(self.TABLE)
            .update({"ai_variations": variations})
            .eq("id", hook_id)
            .execute()
        )

    async def count(self, *, user_id: str) -> int:
        response = await (
            self.client.table(self.TABLE)
            .select("id", count="exact")
            .eq("user_id", user_id)
            .execute()
        )
        return response.count or 0
