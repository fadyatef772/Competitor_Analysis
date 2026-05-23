"""
Embeddings Service — Gemini text-embedding-004 (768-dim) padded to 1536-dim.

Two semantic spaces, one model.  The same Gemini embedding endpoint serves
both:

  - ``embed_caption(text)``     → for ``viral_posts.embedding``
  - ``embed_visual_fingerprint(fp_text)`` → for ``viral_posts.visual_embedding``

We expose them as separate methods because callers think in those terms,
and a future migration to a dedicated vision-embedding model (e.g. CLIP
text encoder) only touches one of the two without disturbing the other.

Caching
-------
Process-local cache on the SHA1 of the input text.  Database persistence
is the durable cache — once a row's ``embedding`` column is set, repeat
calls hit the DB cache via the EcosystemWriter, not this service.

Padding rationale
-----------------
The pgvector columns were sized 1536 in v2 to accommodate Anthropic's
older Voyage embeddings (or fused AraBERT 768 + CLIP 512 + 256 padding).
Gemini's ``text-embedding-004`` is 768-dim.  We right-pad with zeros so
the column width is preserved — cosine similarity is unchanged because
zero-padding contributes 0 to the dot product on both sides.

Future-proofing: when Anthropic's embedding model (Voyage or its
successor) becomes available via ``LLMClient.embed()``, we won't need to
change anything here; the LLMClient takes care of provider routing.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from app.core.logging import get_logger
from app.services.llm_client import (
    LLMClient,
    UnsupportedCapabilityError,
    cache_key_for_text,
    get_llm_client,
)

logger = get_logger("embeddings_service")


class EmbeddingsService:
    """
    Async text embedder backed by the shared ``LLMClient``.

    Both embedding methods return a list of floats of width
    ``settings.pgvector_dim`` (default 1536).  Empty / failed inputs
    return a zero vector of the same width so writers can persist
    consistently without branching on success/failure.
    """

    def __init__(self, *, llm: Optional[LLMClient] = None) -> None:
        self._llm = llm or get_llm_client()
        self._cache: Dict[str, List[float]] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def available(self) -> bool:
        return self._llm.available and self._llm.supports_embeddings

    async def embed_caption(self, caption: str) -> List[float]:
        """
        Embed the caption text of a post for semantic-similarity search.

        Falls back to a zero vector if no provider supports embeddings —
        callers always get a usable list back.
        """
        return await self._embed(caption, kind="caption")

    async def embed_visual_fingerprint(self, fingerprint_text: str) -> List[float]:
        """
        Embed a structured visual fingerprint string for
        visually-similar-posts search.

        Same model as captions — the semantic space differs only by the
        kind of text we feed in (vision-extractor's ``fingerprint_text``).
        """
        return await self._embed(fingerprint_text, kind="visual")

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    async def _embed(self, text: str, *, kind: str) -> List[float]:
        from app.core.config import get_settings
        dim = get_settings().pgvector_dim

        text = (text or "").strip()
        if not text:
            return [0.0] * dim

        cache_key = f"{kind}:{cache_key_for_text(text)}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        if not self.available:
            logger.debug("embed_skipped_no_provider", kind=kind)
            return [0.0] * dim

        try:
            vec = await self._llm.embed(text)
        except UnsupportedCapabilityError as exc:
            logger.warning("embed_unsupported", kind=kind, error=str(exc))
            return [0.0] * dim
        except Exception as exc:
            logger.warning("embed_call_failed", kind=kind, error=str(exc))
            return [0.0] * dim

        # Defensive: LLMClient already pads, but enforce here too.
        if len(vec) < dim:
            vec = vec + [0.0] * (dim - len(vec))
        elif len(vec) > dim:
            vec = vec[:dim]

        self._cache[cache_key] = vec
        return vec


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_embeddings_singleton: Optional[EmbeddingsService] = None


def get_embeddings_service() -> EmbeddingsService:
    global _embeddings_singleton
    if _embeddings_singleton is None:
        _embeddings_singleton = EmbeddingsService()
    return _embeddings_singleton
