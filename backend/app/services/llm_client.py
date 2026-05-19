"""
Unified LLM client — swap provider via LLM_PROVIDER env var.

  LLM_PROVIDER=groq      → Groq free tier (llama-3.3-70b / llama-3.1-8b)
  LLM_PROVIDER=anthropic → Anthropic Claude (sonnet-4-6 / haiku-4-5)

Both expose the same interface:
  await llm.complete(prompt, tier="quality"|"volume", max_tokens=800) -> str
"""

from __future__ import annotations

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("llm_client")

# --- model maps ---------------------------------------------------------------

_GROQ_MODELS = {
    "quality": "llama-3.3-70b-versatile",
    "volume":  "llama-3.1-8b-instant",
}
_ANTHROPIC_MODELS = {
    "quality": "claude-sonnet-4-6",
    "volume":  "claude-haiku-4-5-20251001",
}


class LLMClient:
    """
    Single entry point for all LLM calls in the intelligence layer.
    Instantiate once per service (or use module-level singleton below).
    """

    def __init__(self):
        settings = get_settings()
        self._provider = (settings.llm_provider or "").lower()
        self._groq_key = settings.groq_api_key
        self._anthropic_key = settings.anthropic_api_key

        # Auto-detect provider when not set
        if not self._provider:
            if self._groq_key:
                self._provider = "groq"
            elif self._anthropic_key:
                self._provider = "anthropic"

        self._client = self._init() if self._provider else None
        if self._client:
            logger.info("llm_client_ready", provider=self._provider)
        else:
            logger.warning("llm_client_no_key", hint="Set GROQ_API_KEY or ANTHROPIC_API_KEY")

    # ------------------------------------------------------------------
    @property
    def available(self) -> bool:
        return self._client is not None

    # ------------------------------------------------------------------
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

        return None

    # ------------------------------------------------------------------
    async def complete(
        self,
        prompt: str,
        *,
        tier: str = "quality",   # "quality" | "volume"
        max_tokens: int = 800,
        system: str | None = None,
    ) -> str:
        """
        Send a user prompt and return the assistant text response.
        Raises RuntimeError if no provider is configured.
        """
        if not self._client:
            raise RuntimeError("No LLM provider configured")

        if self._provider == "groq":
            return await self._groq_complete(prompt, tier=tier, max_tokens=max_tokens, system=system)
        return await self._anthropic_complete(prompt, tier=tier, max_tokens=max_tokens, system=system)

    # ------------------------------------------------------------------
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
