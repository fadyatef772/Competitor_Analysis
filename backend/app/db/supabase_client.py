"""
Supabase client wrappers.

Two clients exist for different trust levels:

- service_client(): uses SERVICE_ROLE_KEY, bypasses RLS. Backend-internal only.
- user_client(jwt): scoped to the requesting user, RLS applies.

Always prefer user_client for read paths that should be tenant-scoped.
Use service_client for cross-user operations (e.g. background workers
mutating jobs they own internally).
"""

from functools import lru_cache

from supabase import AsyncClient, acreate_client

from app.core.config import get_settings


_service_client: AsyncClient | None = None


async def get_service_client() -> AsyncClient:
    """Return a singleton service-role client. Bypasses RLS."""
    global _service_client
    if _service_client is None:
        settings = get_settings()
        _service_client = await acreate_client(
            settings.supabase_url,
            settings.supabase_service_role_key,
        )
    return _service_client


async def get_user_client(access_token: str) -> AsyncClient:
    """
    Build a user-scoped client where queries run with the user's JWT.
    RLS policies enforce row-level access automatically.
    """
    settings = get_settings()
    client = await acreate_client(settings.supabase_url, settings.supabase_anon_key)
    # Inject the user's JWT so PostgREST sees auth.uid() == user's id
    await client.auth.set_session(access_token, refresh_token="")
    return client
