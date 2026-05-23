"""
Connected AI Intelligence — Ecosystem Writer.

Central fan-out service.  Takes one enriched post (the canonical shape
produced by IGScraperFacade) plus optional visual + AI analyses and
atomically writes it into every part of the intelligence graph:

    enriched post
        │
        ├──► viral_posts          (post + AI prompts + visual fingerprint + embeddings)
        ├──► hook_library         (the hook framework, deduped per user)
        └──► viral_post_personas  (M:N links to matched audience personas)

This module is the SINGLE place where scraped data becomes durable
intelligence — no router or pipeline should write to these tables
directly.  That keeps the ecosystem consistent: every saved viral post
guarantees that its hook is in the hook_library, its persona matches
are in the join table, and its caption + visual embeddings are
populated for similarity search.

Embedding generation
--------------------
After the viral_posts row is upserted, the writer generates the caption
embedding and the visual-fingerprint embedding via
``EmbeddingsService`` and UPDATEs the row in place.  Both columns are
``vector(1536)``; the embeddings service right-pads Gemini's 768-dim
output to fit.

When no embedding-capable provider is configured (no GEMINI_API_KEY),
the embeddings come back as zero vectors and the UPDATE is skipped so
NULL columns stay NULL — the similarity-search RPCs filter for non-null
embeddings, so this is the right behaviour.
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional

from supabase import AsyncClient

from app.core.logging import get_logger
from app.db.repositories.hooks import HooksRepository
from app.db.repositories.personas import PersonasRepository
from app.db.repositories.viral_posts import ViralPostsRepository
from app.services.intelligence.embeddings import (
    EmbeddingsService,
    get_embeddings_service,
)

logger = get_logger("ecosystem_writer")


# ---------------------------------------------------------------------------
# Persona matching — rule-based, runs against personas already in the DB
# for this user.  Stage E will add embedding-based matching on top.
# ---------------------------------------------------------------------------

def _score_persona_match(
    post: Dict[str, Any],
    visual: Optional[Dict[str, Any]],
    persona: Dict[str, Any],
) -> tuple[float, List[str]]:
    """
    Return ``(match_score_0_1, reasons)`` for one (post, persona) pair.

    Rule-based scoring with four signals:
      - hook_type ∈ persona.preferred_hook_types     (+0.30)
      - visual_style ≈ persona.preferred_visual_style (+0.25)
      - psychological trigger overlap                 (+0.25 max)
      - niche match                                   (+0.20)
    """
    score = 0.0
    reasons: List[str] = []

    # Hook alignment
    hook_type = post.get("hook_type") or (post.get("content_dna") or {}).get("hook_type")
    preferred_hooks = persona.get("preferred_hook_types") or []
    if hook_type and isinstance(preferred_hooks, list) and hook_type in preferred_hooks:
        score += 0.30
        reasons.append(f"hook:{hook_type}")

    # Visual style alignment
    post_visual = (
        (visual or {}).get("visual_style")
        or post.get("visual_style")
    )
    pref_visual = persona.get("preferred_visual_style") or ""
    if post_visual and pref_visual and (
        post_visual == pref_visual
        or post_visual in pref_visual
        or pref_visual in post_visual
    ):
        score += 0.25
        reasons.append(f"visual:{post_visual}")

    # Psychological driver overlap
    triggers = set(post.get("psychological_triggers") or [])
    drivers = set(persona.get("psychological_drivers") or [])
    overlap = triggers & drivers
    if overlap:
        score += min(0.25, 0.10 * len(overlap))
        reasons.append(f"psych:{','.join(sorted(overlap))}")

    # Niche match
    post_niche = post.get("niche") or post.get("category")
    persona_niche = persona.get("niche")
    if post_niche and persona_niche and post_niche.lower() == persona_niche.lower():
        score += 0.20
        reasons.append(f"niche:{post_niche}")

    return round(min(score, 1.0), 3), reasons


# ---------------------------------------------------------------------------
# Shape adapters — turn one enriched post into the row shapes each table
# expects.  Kept as pure functions for testability.
# ---------------------------------------------------------------------------

def _build_viral_post_row(
    *,
    user_id: str,
    post: Dict[str, Any],
    niche: Optional[str],
    visual: Optional[Dict[str, Any]],
    prompts: Optional[Dict[str, Any]],
    scraper_source: str,
) -> Dict[str, Any]:
    """Project an enriched post into the viral_posts row shape."""
    visual = visual or {}
    prompts = prompts or {}
    content_dna = post.get("content_dna") or {}

    return {
        "user_id":           user_id,
        "post_id":           post.get("shortcode") or post.get("post_id") or "",
        "username":          post.get("username") or "",
        "caption":           post.get("caption") or "",
        "image_url":         post.get("image_url") or post.get("thumbnail_url"),
        "is_video":          (post.get("content_type") == "video"),
        "likes":             int(post.get("likes", 0) or 0),
        "comments_count":    int(post.get("comments_count", 0) or 0),
        "views":             int(post.get("views", 0) or 0),
        "posted_at":         post.get("posted_at"),

        # Viral scoring
        "viral_score":       float(post.get("viral_score", 0) or 0),
        "engagement_score":  float(content_dna.get("viral_score", post.get("viral_score", 0)) or 0),
        "engagement_rate":   float(post.get("engagement_rate", 0) or 0),
        "trend_influence":   float(content_dna.get("trend_influence", 0) or 0),
        "audience_resonance": float(content_dna.get("audience_resonance", 0) or 0),

        # Content DNA
        "hook_type":         content_dna.get("hook_type") or post.get("hook_type"),
        "hook_text":         content_dna.get("hook_text") or post.get("hook"),
        "caption_dna":       content_dna.get("caption_dna") or {},
        "hashtag_dna":       post.get("hashtags") or [],
        "design_dna":        content_dna.get("design_dna") or {},

        # AI analysis (will be enriched in Stage E)
        "reverse_engineered": content_dna.get("reverse_engineered") or {},
        "why_it_worked":     content_dna.get("why_it_worked"),
        "emotional_triggers": post.get("psychological_triggers") or [],
        "cta_type":           content_dna.get("cta_type") or post.get("cta"),

        # AI-generated reusable assets
        "image_prompt":       prompts.get("image_prompt"),
        "caption_prompt":     prompts.get("caption_prompt"),
        "recreation_brief":   prompts.get("recreation_brief"),

        # Psychology (first-class)
        "psychological_triggers": post.get("psychological_triggers") or [],
        "psych_archetype":         content_dna.get("psych_archetype"),

        # Visual fingerprint (first-class — promoted from design_dna)
        "visual_style":       post.get("visual_style") or visual.get("visual_style"),
        "aesthetic_category": visual.get("aesthetic_category"),
        "color_palette_name": visual.get("color_palette_name"),
        "dominant_colors":    visual.get("dominant_colors") or [],
        "lighting_style":     visual.get("lighting_style"),
        "composition_style":  visual.get("composition_style"),

        # Provenance
        "niche":              niche,
        "category":           niche,                # back-compat with v2 column
        "scraper_source":     scraper_source,

        # Embeddings — left NULL; Stage E will populate via separate update.
    }


def _build_hook_row(
    *,
    user_id: str,
    post: Dict[str, Any],
    niche: Optional[str],
    source_post_id: Optional[str],
) -> Optional[Dict[str, Any]]:
    """Project an enriched post into the hook_library row shape, or None."""
    content_dna = post.get("content_dna") or {}
    hook_text = content_dna.get("hook_text") or post.get("hook")
    hook_type = content_dna.get("hook_type") or post.get("hook_type")

    if not hook_text or not hook_type:
        return None

    # Map our 10-class hook_type taxonomy onto the DB CHECK constraint:
    #   curiosity|emotional|social_proof|storytelling|direct|
    #   urgency|exclusivity|transformation|question|controversy
    valid = {
        "curiosity", "emotional", "social_proof", "storytelling", "direct",
        "urgency", "exclusivity", "transformation", "question", "controversy",
    }
    if hook_type not in valid:
        hook_type = "direct"

    dedup_key = hook_text.strip()[:200]

    return {
        "user_id":             user_id,
        "source_post_id":      source_post_id,
        "username":            post.get("username") or "",
        "hook_type":           hook_type,
        "hook_text":           hook_text,
        "hook_framework":      content_dna.get("hook_framework"),
        "emotional_intent":    (post.get("psychological_triggers") or [None])[0],
        "niche":               niche,
        "language":            "ar" if content_dna.get("is_arabic") else "en",
        "avg_engagement_rate": float(post.get("engagement_rate", 0) or 0),
        "times_seen":          1,
        "virality_signal":     float(post.get("viral_score", 0) or 0),
        "dedup_key":           dedup_key,
    }


# ---------------------------------------------------------------------------
# Public API — the one function routers and pipelines call.
# ---------------------------------------------------------------------------

class EcosystemWriter:
    """
    Atomic fan-out writer for one scraped post.

    Every public router that produces a viral post should funnel through
    this class — never write to ``viral_posts``/``hook_library`` directly.

    Example::

        writer = EcosystemWriter(db_client)
        result = await writer.persist_one(
            user_id=user.id,
            post=enriched_post,
            visual_analysis=vis,
            prompts={"image_prompt": ..., "caption_prompt": ..., "recreation_brief": ...},
            niche="sportswear",
            scraper_source="playwright",
        )
        # result == {"viral_post_id": "...", "hook_id": "...", "persona_matches": 3}
    """

    def __init__(
        self,
        client: AsyncClient,
        *,
        embeddings: Optional[EmbeddingsService] = None,
    ):
        self.client = client
        self._posts       = ViralPostsRepository(client)
        self._hooks       = HooksRepository(client)
        self._personas    = PersonasRepository(client)
        self._embeddings  = embeddings or get_embeddings_service()

    # ── Single-post atomic write ──────────────────────────────────────────

    async def persist_one(
        self,
        *,
        user_id: str,
        post: Dict[str, Any],
        visual_analysis: Optional[Dict[str, Any]] = None,
        prompts: Optional[Dict[str, Any]] = None,
        niche: Optional[str] = None,
        scraper_source: str = "playwright",
    ) -> Dict[str, Any]:
        """
        Persist one post + its hook + its persona matches.

        Returns a summary dict with the IDs of created/updated rows.  Each
        sub-write is wrapped in try/except so a single failure (e.g. RLS
        rejection) is logged but does not abort the rest of the fan-out.
        """
        summary: Dict[str, Any] = {
            "viral_post_id":   None,
            "hook_id":         None,
            "persona_matches": 0,
            "errors":          [],
        }

        # ── 1. viral_posts ───────────────────────────────────────────────
        viral_row = _build_viral_post_row(
            user_id=user_id,
            post=post,
            niche=niche,
            visual=visual_analysis,
            prompts=prompts,
            scraper_source=scraper_source,
        )
        viral_post_id: Optional[str] = None
        try:
            written = await self._posts.upsert_many([viral_row])
            if written:
                viral_post_id = written[0].get("id")
                summary["viral_post_id"] = viral_post_id
                logger.info(
                    "✅ ecosystem_viral_post_written",
                    post_id=viral_row["post_id"],
                    viral_post_id=viral_post_id,
                )
        except Exception as exc:
            logger.error("❌ ecosystem_viral_post_failed", error=str(exc))
            summary["errors"].append(f"viral_posts:{exc}")

        # ── 1b. embeddings (caption + visual) ─────────────────────────────
        # Generated AFTER the upsert because we need the row to exist to
        # UPDATE it.  Skipped silently when no embedding-capable provider
        # is configured.
        if viral_post_id and self._embeddings.available:
            try:
                await self._update_embeddings(
                    viral_post_id=viral_post_id,
                    post=post,
                    visual_analysis=visual_analysis,
                )
                summary["embeddings_updated"] = True
            except Exception as exc:
                logger.warning("⚠️ ecosystem_embeddings_failed", error=str(exc))
                summary["embeddings_updated"] = False
                summary["errors"].append(f"embeddings:{exc}")
        else:
            summary["embeddings_updated"] = False

        # ── 2. hook_library ──────────────────────────────────────────────
        hook_row = _build_hook_row(
            user_id=user_id,
            post=post,
            niche=niche,
            source_post_id=viral_post_id,
        )
        if hook_row:
            try:
                hook_written = await self._hooks.upsert(hook_row)
                summary["hook_id"] = hook_written.get("id") if isinstance(hook_written, dict) else None
                logger.info("✅ ecosystem_hook_written", hook_id=summary["hook_id"])
            except Exception as exc:
                logger.warning("⚠️ ecosystem_hook_failed", error=str(exc))
                summary["errors"].append(f"hook_library:{exc}")

        # ── 3. viral_post_personas ───────────────────────────────────────
        if viral_post_id:
            try:
                matches = await self._match_and_link_personas(
                    user_id=user_id,
                    viral_post_id=viral_post_id,
                    post=post,
                    visual_analysis=visual_analysis,
                    niche=niche,
                )
                summary["persona_matches"] = matches
            except Exception as exc:
                logger.warning("⚠️ ecosystem_persona_link_failed", error=str(exc))
                summary["errors"].append(f"viral_post_personas:{exc}")

        return summary

    # ── Bulk variant for a batch of posts (e.g. one profile scrape) ──────

    async def persist_many(
        self,
        *,
        user_id: str,
        posts: List[Dict[str, Any]],
        niche: Optional[str] = None,
        scraper_source: str = "playwright",
        prompts_by_shortcode: Optional[Dict[str, Dict[str, Any]]] = None,
        visual_by_shortcode:  Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Persist a batch of posts in sequence (not concurrently — Supabase
        RPC backpressure can spike under burst writes).  Returns one
        summary dict per post.
        """
        prompts_by_shortcode = prompts_by_shortcode or {}
        visual_by_shortcode = visual_by_shortcode or {}

        summaries: List[Dict[str, Any]] = []
        for p in posts:
            key = p.get("shortcode") or p.get("post_id") or ""
            summary = await self.persist_one(
                user_id=user_id,
                post=p,
                visual_analysis=visual_by_shortcode.get(key),
                prompts=prompts_by_shortcode.get(key),
                niche=niche,
                scraper_source=scraper_source,
            )
            summaries.append(summary)

        successful = sum(1 for s in summaries if s["viral_post_id"])
        logger.info(
            "✅ ecosystem_batch_done",
            niche=niche,
            attempted=len(posts),
            persisted=successful,
        )
        return summaries

    # ── Internal: persona matching + link inserts ─────────────────────────

    # ── Internal: embeddings ──────────────────────────────────────────────

    async def _update_embeddings(
        self,
        *,
        viral_post_id: str,
        post: Dict[str, Any],
        visual_analysis: Optional[Dict[str, Any]],
    ) -> None:
        """
        Generate caption + visual embeddings and UPDATE the viral_posts
        row.  The vector columns are 1536-wide; ``EmbeddingsService`` pads
        Gemini's 768-dim output to fit.

        We only write columns we actually have embeddings for, so a post
        without a visual analysis still gets its caption embedding stored.
        """
        update_payload: Dict[str, Any] = {}

        # Caption embedding — text-based semantic space
        caption = (post.get("caption") or "").strip()
        if caption:
            cap_vec = await self._embeddings.embed_caption(caption)
            if any(v != 0.0 for v in cap_vec):
                update_payload["embedding"] = cap_vec

        # Visual embedding — derived from the structured fingerprint
        # produced by VisionExtractor in the hybrid VisualAnalyzer path.
        fingerprint = (visual_analysis or {}).get("fingerprint_text") or ""
        if fingerprint:
            vis_vec = await self._embeddings.embed_visual_fingerprint(fingerprint)
            if any(v != 0.0 for v in vis_vec):
                update_payload["visual_embedding"] = vis_vec

        if not update_payload:
            logger.debug("ecosystem_embeddings_skipped_empty", viral_post_id=viral_post_id)
            return

        await (
            self.client.table("viral_posts")
            .update(update_payload)
            .eq("id", viral_post_id)
            .execute()
        )
        logger.info(
            "✅ ecosystem_embeddings_updated",
            viral_post_id=viral_post_id,
            fields=list(update_payload.keys()),
        )

    # ── Internal: persona matching ────────────────────────────────────────

    async def _match_and_link_personas(
        self,
        *,
        user_id: str,
        viral_post_id: str,
        post: Dict[str, Any],
        visual_analysis: Optional[Dict[str, Any]],
        niche: Optional[str] = None,
    ) -> int:
        """
        Score this post against every persona this user owns, then upsert
        links for matches above the threshold.  Returns the number of
        persona links created/refreshed.
        """
        # Inject niche into the post copy so the matcher's niche signal fires
        post_for_match = dict(post)
        if niche and not post_for_match.get("niche"):
            post_for_match["niche"] = niche

        personas = await self._personas.list_for_user(user_id=user_id, limit=200)
        if not personas:
            return 0

        THRESHOLD = 0.40
        rows: List[Dict[str, Any]] = []
        for persona in personas:
            score, reasons = _score_persona_match(post_for_match, visual_analysis, persona)
            if score >= THRESHOLD:
                rows.append({
                    "viral_post_id": viral_post_id,
                    "persona_id":    persona["id"],
                    "user_id":       user_id,
                    "match_score":   score,
                    "match_reasons": reasons,
                })

        if not rows:
            return 0

        # Upsert into viral_post_personas (PK = viral_post_id + persona_id)
        try:
            await (
                self.client.table("viral_post_personas")
                .upsert(rows, on_conflict="viral_post_id,persona_id")
                .execute()
            )
            logger.info(
                "✅ ecosystem_persona_links_upserted",
                viral_post_id=viral_post_id,
                count=len(rows),
            )
            return len(rows)
        except Exception as exc:
            logger.warning("⚠️ ecosystem_persona_link_upsert_failed", error=str(exc))
            return 0


# ---------------------------------------------------------------------------
# Stable shortcode hashing — used by callers to build deterministic keys
# when matching prompts/visual analyses back to their source posts.
# ---------------------------------------------------------------------------

def post_key(post: Dict[str, Any]) -> str:
    """
    Stable identifier for a post within one batch.

    Prefer ``shortcode`` (Instagram's own), then ``post_id``, falling back
    to a sha1 of the caption + image_url.  Used by ``persist_many`` to
    match per-post prompt/visual maps without coupling callers to a
    specific ID strategy.
    """
    sc = post.get("shortcode") or post.get("post_id")
    if sc:
        return str(sc)
    seed = (post.get("caption", "") + "|" + (post.get("image_url") or ""))
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:12]
