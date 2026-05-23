"""
Unified LLM client — single entry point for all AI calls.

Providers (set via ``LLM_PROVIDER`` env var or autodetected from API keys):

    groq        →  free tier   (llama-3.3-70b / llama-3.1-8b)        text only
    anthropic   →  production  (claude-sonnet-4-6 / claude-haiku-4-5)  text + vision + embeddings (via Voyage)
    gemini      →  dev default (gemini-1.5-flash + text-embedding-004) text + vision + embeddings

Public interface (the same call signature works on any provider — when a
capability is missing on the current provider the client falls back where
possible or raises ``UnsupportedCapabilityError``)::

    await llm.complete(prompt, tier="quality"|"volume", max_tokens=800) -> str
    await llm.vision(prompt, image_bytes, mime="image/jpeg")            -> str
    await llm.embed("text to embed")                                     -> list[float]  (pgvector_dim padded)

Provider selection logic
------------------------
1. ``LLM_PROVIDER`` env var explicitly set                              → that provider
2. ``GEMINI_API_KEY`` set                                                → gemini   (Stage E dev default)
3. ``ANTHROPIC_API_KEY`` set                                             → anthropic
4. ``GROQ_API_KEY`` set                                                  → groq
5. Otherwise                                                             → no LLM, ``available`` is False
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
from typing import List, Optional

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("llm_client")


# ---------------------------------------------------------------------------
# Per-provider model maps
# ---------------------------------------------------------------------------

_GROQ_MODELS = {
    "quality": "llama-3.3-70b-versatile",
    "volume":  "llama-3.1-8b-instant",
}
_ANTHROPIC_MODELS = {
    "quality": "claude-sonnet-4-6",
    "volume":  "claude-haiku-4-5-20251001",
}
# Gemini model names come from settings (env-overridable) — see config.py


class UnsupportedCapabilityError(RuntimeError):
    """Raised when the current provider doesn't support the requested call."""


# ---------------------------------------------------------------------------
# LLMClient
# ---------------------------------------------------------------------------


class LLMClient:
    """
    Single async client for text / vision / embeddings.

    Stateless across requests — instantiate once per service or use a
    module-level singleton.  Thread-safe under asyncio.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._provider = (self._settings.llm_provider or "").lower()
        self._groq_key      = self._settings.groq_api_key
        self._anthropic_key = self._settings.anthropic_api_key
        self._gemini_key    = self._settings.gemini_api_key

        # Auto-detect provider when not set.  Gemini wins by default
        # because Stage E was approved with Gemini for dev.
        if not self._provider:
            if self._gemini_key:
                self._provider = "gemini"
            elif self._anthropic_key:
                self._provider = "anthropic"
            elif self._groq_key:
                self._provider = "groq"

        self._client = self._init() if self._provider else None
        if self._client is not None:
            logger.info("llm_client_ready", provider=self._provider)
        else:
            logger.warning(
                "llm_client_no_key",
                hint="Set GEMINI_API_KEY (recommended for dev), ANTHROPIC_API_KEY, or GROQ_API_KEY",
            )

    # ---------------------------------------------------------------------
    # Public properties
    # ---------------------------------------------------------------------

    @property
    def available(self) -> bool:
        return self._client is not None

    @property
    def provider(self) -> Optional[str]:
        return self._provider or None

    @property
    def supports_vision(self) -> bool:
        return self._provider in ("gemini", "anthropic") and self.available

    @property
    def supports_embeddings(self) -> bool:
        return self._provider in ("gemini",) and self.available

    # ---------------------------------------------------------------------
    # Initialisation per provider
    # ---------------------------------------------------------------------

    def _init(self):
        if self._provider == "groq":
            try:
                from groq import AsyncGroq
                return AsyncGroq(api_key=self._groq_key)
            except ImportError:
                logger.warning("groq_not_installed", hint="pip install groq")
                return None

        if self._provider == "anthropic":
            try:
                import anthropic
                return anthropic.AsyncAnthropic(api_key=self._anthropic_key)
            except ImportError:
                logger.warning("anthropic_not_installed")
                return None

        if self._provider == "gemini":
            try:
                import google.generativeai as genai
                genai.configure(api_key=self._gemini_key)
                # We don't pre-instantiate models because Gemini's SDK
                # treats each model name as its own GenerativeModel instance.
                # We hold the module itself as the "client" sentinel and
                # build per-call GenerativeModel objects.
                return genai
            except ImportError:
                logger.warning("gemini_not_installed", hint="pip install google-generativeai")
                return None

        return None

    # ---------------------------------------------------------------------
    # Public: text completion
    # ---------------------------------------------------------------------

    async def complete(
        self,
        prompt: str,
        *,
        tier: str = "quality",   # "quality" | "volume"
        max_tokens: int = 800,
        system: str | None = None,
    ) -> str:
        """Send a user prompt and return the assistant text response."""
        if not self._client:
            raise RuntimeError("No LLM provider configured")

        if self._provider == "groq":
            return await self._groq_complete(prompt, tier=tier, max_tokens=max_tokens, system=system)
        if self._provider == "anthropic":
            return await self._anthropic_complete(prompt, tier=tier, max_tokens=max_tokens, system=system)
        if self._provider == "gemini":
            return await self._gemini_complete(prompt, max_tokens=max_tokens, system=system)
        raise RuntimeError(f"Unknown provider: {self._provider}")

    # ---------------------------------------------------------------------
    # Public: vision (image understanding)
    # ---------------------------------------------------------------------

    async def vision(
        self,
        prompt: str,
        image_bytes: bytes,
        *,
        mime_type: str = "image/jpeg",
        max_tokens: int = 1200,
        system: str | None = None,
    ) -> str:
        """
        Run a vision prompt against an image.

        Returns the model's text response (may be JSON; caller parses).

        Raises ``UnsupportedCapabilityError`` when the current provider has
        no vision channel (e.g. Groq).
        """
        if not self._client:
            raise RuntimeError("No LLM provider configured")
        if not self.supports_vision:
            raise UnsupportedCapabilityError(
                f"Provider '{self._provider}' does not support vision. "
                f"Set GEMINI_API_KEY or ANTHROPIC_API_KEY."
            )

        if self._provider == "gemini":
            return await self._gemini_vision(prompt, image_bytes, mime_type, max_tokens, system)
        if self._provider == "anthropic":
            return await self._anthropic_vision(prompt, image_bytes, mime_type, max_tokens, system)
        raise UnsupportedCapabilityError(self._provider)

    # ---------------------------------------------------------------------
    # Public: embeddings
    # ---------------------------------------------------------------------

    async def embed(self, text: str) -> List[float]:
        """
        Return a vector embedding of ``text``.

        Output is RIGHT-PADDED with zeros to ``pgvector_dim`` (default 1536)
        so it matches the column width of ``viral_posts.embedding``.

        Raises ``UnsupportedCapabilityError`` if the current provider has
        no embedding endpoint (Groq/Anthropic via this client).
        """
        if not self._client:
            raise RuntimeError("No LLM provider configured")
        if not self.supports_embeddings:
            raise UnsupportedCapabilityError(
                f"Provider '{self._provider}' has no embedding endpoint. "
                f"Set GEMINI_API_KEY to enable embeddings."
            )
        text = (text or "").strip()
        if not text:
            return [0.0] * self._settings.pgvector_dim

        if self._provider == "gemini":
            return await self._gemini_embed(text)
        raise UnsupportedCapabilityError(self._provider)

    # ---------------------------------------------------------------------
    # Provider implementations — Groq
    # ---------------------------------------------------------------------

    async def _groq_complete(self, prompt: str, *, tier: str, max_tokens: int, system: str | None) -> str:
        model = _GROQ_MODELS.get(tier, _GROQ_MODELS["quality"])
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = await self._client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            messages=messages,
        )
        return resp.choices[0].message.content or ""

    # ---------------------------------------------------------------------
    # Provider implementations — Anthropic
    # ---------------------------------------------------------------------

    async def _anthropic_complete(self, prompt: str, *, tier: str, max_tokens: int, system: str | None) -> str:
        model = _ANTHROPIC_MODELS.get(tier, _ANTHROPIC_MODELS["quality"])
        kwargs: dict = dict(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        if system:
            kwargs["system"] = system
        resp = await self._client.messages.create(**kwargs)
        return resp.content[0].text or ""

    async def _anthropic_vision(
        self,
        prompt: str,
        image_bytes: bytes,
        mime_type: str,
        max_tokens: int,
        system: str | None,
    ) -> str:
        model = _ANTHROPIC_MODELS["quality"]
        image_b64 = base64.b64encode(image_bytes).decode("ascii")
        content = [
            {
                "type": "image",
                "source": {"type": "base64", "media_type": mime_type, "data": image_b64},
            },
            {"type": "text", "text": prompt},
        ]
        kwargs: dict = dict(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": content}],
        )
        if system:
            kwargs["system"] = system
        resp = await self._client.messages.create(**kwargs)
        return resp.content[0].text or ""

    # ---------------------------------------------------------------------
    # Provider implementations — Gemini
    #
    # The official google-generativeai SDK is synchronous on most surfaces;
    # we run blocking calls in a thread executor so this client stays
    # fully async-friendly.
    # ---------------------------------------------------------------------

    async def _gemini_complete(self, prompt: str, *, max_tokens: int, system: str | None) -> str:
        model_name = self._settings.gemini_text_model

        def _call() -> str:
            model = self._client.GenerativeModel(
                model_name=model_name,
                system_instruction=system,
            )
            resp = model.generate_content(
                prompt,
                generation_config={"max_output_tokens": max_tokens},
            )
            return (resp.text or "").strip()

        return await asyncio.to_thread(_call)

    async def _gemini_vision(
        self,
        prompt: str,
        image_bytes: bytes,
        mime_type: str,
        max_tokens: int,
        system: str | None,
    ) -> str:
        model_name = self._settings.gemini_vision_model

        def _call() -> str:
            model = self._client.GenerativeModel(
                model_name=model_name,
                system_instruction=system,
            )
            # The SDK accepts a list of parts; an "inline" image dict carries the bytes.
            parts = [
                {"mime_type": mime_type, "data": image_bytes},
                prompt,
            ]
            resp = model.generate_content(
                parts,
                generation_config={"max_output_tokens": max_tokens},
            )
            return (resp.text or "").strip()

        return await asyncio.to_thread(_call)

    async def _gemini_embed(self, text: str) -> List[float]:
        model_name = self._settings.gemini_embedding_model
        target_dim = self._settings.pgvector_dim
        native_dim = self._settings.gemini_embedding_dim

        def _call() -> List[float]:
            res = self._client.embed_content(
                model=model_name,
                content=text,
                task_type="RETRIEVAL_DOCUMENT",
            )
            # SDK returns {"embedding": [...float...]}
            emb = res.get("embedding") if isinstance(res, dict) else getattr(res, "embedding", None)
            if not emb:
                return [0.0] * target_dim
            vec = list(emb)
            # Right-pad with zeros to fill the pgvector column width.
            if len(vec) < target_dim:
                vec.extend([0.0] * (target_dim - len(vec)))
            return vec[:target_dim]

        return await asyncio.to_thread(_call)


# ---------------------------------------------------------------------------
# Module-level singleton.  Importing the symbol gives every caller the same
# (cached) instance, so configure() runs once per process.
# ---------------------------------------------------------------------------

_llm_singleton: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _llm_singleton
    if _llm_singleton is None:
        _llm_singleton = LLMClient()
    return _llm_singleton


def cache_key_for_text(text: str) -> str:
    """Stable cache key for embedding/completion caches."""
    return hashlib.sha1((text or "").encode("utf-8")).hexdigest()[:16]
