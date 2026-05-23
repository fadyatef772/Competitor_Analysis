"""
Vision Extractor — structured visual fingerprint for one image.

Downloads the image, sends it to the configured vision LLM (Gemini for dev,
Anthropic for prod), and parses the response into a typed dict that feeds
both the visual analyzer (merge with Pillow color/brightness ground truth)
and the embeddings service (the fingerprint text becomes the source string
for the ``visual_embedding`` column).

Public API
----------
    extractor = VisionExtractor()
    fp = await extractor.extract(image_url)
    # fp == {
    #     "success":           True,
    #     "visual_style":      "editorial_fashion",
    #     "aesthetic_category":"luxury_dark",
    #     "composition_style": "rule_of_thirds",
    #     "lighting_style":    "dark_cinematic",
    #     "color_palette_name":"monochrome_neutral",
    #     "brand_archetype":   "the_outlaw",
    #     "target_emotion":    "aspiration",
    #     "psychological_triggers": ["aspiration","competition"],
    #     "subjects":          ["athlete","sneakers"],
    #     "key_visual_elements": ["shadowed silhouette","wet pavement","neon accent"],
    #     "recreation_directives": "Shoot at golden hour with low-key fill…",
    #     "fingerprint_text":  "<dense paragraph used for embedding>",
    #     "raw_model_response": "<original LLM text — for debug>",
    # }

Caching
-------
Results are cached in-process by SHA1 of the image URL.  At the database
layer the writer caches the fingerprint as a JSON column on the
``viral_posts`` row — so this in-process cache only matters for
re-extraction within the same process (e.g. a profile scrape that hits
the same featured image multiple times).
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, Optional

import httpx

from app.core.logging import get_logger
from app.services.llm_client import (
    LLMClient,
    UnsupportedCapabilityError,
    get_llm_client,
)

logger = get_logger("vision_extractor")


_SYSTEM_PROMPT = """You are a senior creative director analysing Instagram marketing visuals
for a competitor-intelligence platform.  Your output is consumed by other
software, so you MUST return ONLY valid minified JSON — no preamble, no
markdown fences, no commentary.

Analyse the image and produce one JSON object with EXACTLY these fields:

{
  "visual_style":          string,   // editorial_fashion | minimal_clean | bold_graphic | lifestyle_candid | product_studio | ugc_authentic | luxury_polished | streetwear_grit
  "aesthetic_category":    string,   // luxury_dark | luxury_light | natural_warm | natural_cool | premium_commercial | playful_pop | utilitarian
  "composition_style":     string,   // rule_of_thirds | centered_symmetry | flat_lay | leading_lines | negative_space | close_up_macro | full_body
  "lighting_style":        string,   // dark_cinematic | natural_daylight | golden_hour | studio_softbox | high_key_white | moody_low_key
  "color_palette_name":    string,   // monochrome_neutral | warm_earth | cool_tech | pastel_soft | high_contrast_bold | desaturated_film
  "brand_archetype":       string,   // the_hero | the_outlaw | the_lover | the_creator | the_sage | the_explorer | the_caregiver | the_ruler | the_innocent | the_jester | the_everyman | the_magician
  "target_emotion":        string,   // aspiration | desire | belonging | confidence | nostalgia | curiosity | empowerment | comfort
  "psychological_triggers": [string, ...],  // 1-3 of: aspiration, competition, discipline, identity, fomo, scarcity, social_proof, transformation, exclusivity, belonging, fear, curiosity
  "subjects":              [string, ...],  // 1-4 concrete nouns in the image: e.g. "athlete", "sneakers", "handbag"
  "key_visual_elements":   [string, ...],  // 3-6 specific visual details that define the image — props, textures, framing devices
  "recreation_directives": string    // 1-2 sentences telling a photographer how to recreate this look
}

Output ONLY the JSON object.  No text before or after.
"""


class VisionExtractor:
    """
    LLM-backed visual fingerprint extractor.

    Construct once per process; safe to share across async tasks.
    """

    def __init__(
        self,
        *,
        llm: Optional[LLMClient] = None,
        http_timeout_s: float = 12.0,
    ) -> None:
        self._llm = llm or get_llm_client()
        self._http_timeout = http_timeout_s
        self._cache: Dict[str, Dict[str, Any]] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def available(self) -> bool:
        return self._llm.available and self._llm.supports_vision

    async def extract(self, image_url: str) -> Dict[str, Any]:
        """
        Extract a structured visual fingerprint for one image URL.

        Always returns a dict.  On failure, returns ``{"success": False,
        "error": "<reason>"}`` so callers can fall back to rule-based.
        """
        if not image_url or not image_url.startswith(("http://", "https://")):
            return {"success": False, "error": "invalid_url"}

        cache_key = self._cache_key(image_url)
        if cache_key in self._cache:
            return self._cache[cache_key]

        if not self.available:
            return {"success": False, "error": "vision_provider_unavailable"}

        # ── Download image ────────────────────────────────────────────────
        try:
            img_bytes, mime_type = await self._download(image_url)
        except Exception as exc:
            logger.warning("⚠️ vision_download_failed", url=image_url[:80], error=str(exc))
            return {"success": False, "error": f"download_failed:{exc}"}

        # ── Call the vision model ─────────────────────────────────────────
        try:
            raw_response = await self._llm.vision(
                prompt="Analyse this Instagram marketing image and produce the JSON described in your instructions.",
                image_bytes=img_bytes,
                mime_type=mime_type,
                max_tokens=1200,
                system=_SYSTEM_PROMPT,
            )
        except UnsupportedCapabilityError as exc:
            return {"success": False, "error": f"unsupported:{exc}"}
        except Exception as exc:
            logger.warning("⚠️ vision_call_failed", url=image_url[:80], error=str(exc))
            return {"success": False, "error": f"vision_call_failed:{exc}"}

        # ── Parse JSON ────────────────────────────────────────────────────
        parsed = self._parse_json(raw_response)
        if not parsed:
            logger.warning("⚠️ vision_response_unparseable", raw=raw_response[:200])
            return {"success": False, "error": "unparseable_response", "raw": raw_response[:500]}

        # Build a dense fingerprint_text for the embedding service.
        fingerprint_text = self._build_fingerprint_text(parsed)

        result: Dict[str, Any] = {
            "success":              True,
            "visual_style":         parsed.get("visual_style") or "",
            "aesthetic_category":   parsed.get("aesthetic_category") or "",
            "composition_style":    parsed.get("composition_style") or "",
            "lighting_style":       parsed.get("lighting_style") or "",
            "color_palette_name":   parsed.get("color_palette_name") or "",
            "brand_archetype":      parsed.get("brand_archetype") or "",
            "target_emotion":       parsed.get("target_emotion") or "",
            "psychological_triggers": parsed.get("psychological_triggers") or [],
            "subjects":             parsed.get("subjects") or [],
            "key_visual_elements":  parsed.get("key_visual_elements") or [],
            "recreation_directives": parsed.get("recreation_directives") or "",
            "fingerprint_text":     fingerprint_text,
            "raw_model_response":   raw_response,
        }
        self._cache[cache_key] = result
        return result

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    @staticmethod
    def _cache_key(image_url: str) -> str:
        return hashlib.sha1(image_url.encode("utf-8")).hexdigest()[:16]

    async def _download(self, url: str) -> tuple[bytes, str]:
        """Fetch the image and infer mime type."""
        async with httpx.AsyncClient(timeout=self._http_timeout, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
            content = resp.content
            mime = resp.headers.get("content-type", "image/jpeg")
            # Strip charset / extra parameters: "image/jpeg; charset=binary" → "image/jpeg"
            mime = mime.split(";")[0].strip() or "image/jpeg"
            # Only accept images Gemini & Anthropic understand
            if not mime.startswith("image/"):
                mime = "image/jpeg"
            return content, mime

    @staticmethod
    def _parse_json(text: str) -> Optional[Dict[str, Any]]:
        """
        Pull the first JSON object out of the model's response.

        Models sometimes wrap their reply in markdown despite instructions,
        so we strip ``` fences before parsing and fall back to a regex
        match if straight ``json.loads`` fails.
        """
        if not text:
            return None
        cleaned = text.strip()
        # Strip code fences if present
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```\s*$", "", cleaned)
        try:
            return json.loads(cleaned)
        except Exception:
            pass
        # Fallback: pull the first {...} block out of the text
        m = re.search(r"\{[\s\S]*\}", cleaned)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
        return None

    @staticmethod
    def _build_fingerprint_text(parsed: Dict[str, Any]) -> str:
        """
        Compose a dense single-paragraph description of the image suitable
        for embedding.  Order: high-level → mid-level → concrete details.
        """
        bits = []
        if parsed.get("visual_style"):
            bits.append(f"Style: {parsed['visual_style']}.")
        if parsed.get("aesthetic_category"):
            bits.append(f"Aesthetic: {parsed['aesthetic_category']}.")
        if parsed.get("lighting_style"):
            bits.append(f"Lighting: {parsed['lighting_style']}.")
        if parsed.get("composition_style"):
            bits.append(f"Composition: {parsed['composition_style']}.")
        if parsed.get("color_palette_name"):
            bits.append(f"Palette: {parsed['color_palette_name']}.")
        if parsed.get("brand_archetype"):
            bits.append(f"Brand archetype: {parsed['brand_archetype']}.")
        if parsed.get("target_emotion"):
            bits.append(f"Target emotion: {parsed['target_emotion']}.")
        if parsed.get("psychological_triggers"):
            bits.append("Triggers: " + ", ".join(parsed["psychological_triggers"]) + ".")
        if parsed.get("subjects"):
            bits.append("Subjects: " + ", ".join(parsed["subjects"]) + ".")
        if parsed.get("key_visual_elements"):
            bits.append("Visual elements: " + ", ".join(parsed["key_visual_elements"]) + ".")
        return " ".join(bits)
