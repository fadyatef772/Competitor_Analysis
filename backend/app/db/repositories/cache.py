"""Durable scrape cache backed by Postgres (replaces filesystem cache)."""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from supabase import AsyncClient


class CacheRepository:
    TABLE = "scrape_cache"

    def __init__(self, client: AsyncClient):
        self.client = client

    @staticmethod
    def _key(key: str) -> str:
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    async def get(self, key: str) -> Optional[Any]:
        hashed = self._key(key)
        now = datetime.now(timezone.utc).isoformat()
        response = (
            await self.client.table(self.TABLE)
            .select("data, expires_at")
            .eq("cache_key", hashed)
            .gt("expires_at", now)
            .maybe_single()
            .execute()
        )
        if response is None or not response.data:
            return None
        return response.data.get("data")

    async def set(self, key: str, value: Any, ttl_hours: int) -> None:
        hashed = self._key(key)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
        await self.client.table(self.TABLE).upsert({
            "cache_key": hashed,
            "data": value,
            "expires_at": expires_at.isoformat(),
        }, on_conflict="cache_key").execute()

    async def purge_expired(self) -> int:
        now = datetime.now(timezone.utc).isoformat()
        response = (
            await self.client.table(self.TABLE)
            .delete()
            .lt("expires_at", now)
            .execute()
        )
        return len(response.data or [])
