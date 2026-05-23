"""
Instagram Visual Intelligence Analyzer.

Analyzes post images to extract:
  - dominant colors (Pillow k-means clustering)
  - visual style classification
  - aesthetic category detection
  - composition analysis
  - AI image prompt generation

OpenCV and NumPy are OPTIONAL (not available in Alpine Docker).
Falls back to Pillow-only analysis when unavailable.
"""

from __future__ import annotations

import io
import math
from typing import Any, Dict, List, Optional

# ── Pillow (required) ────────────────────────────────────────────────────────
try:
    from PIL import Image, ImageStat, ImageFilter
    _HAS_PIL = True
except ImportError:
    _HAS_PIL = False
    Image = None  # type: ignore[assignment]
    ImageStat = None  # type: ignore[assignment]
    ImageFilter = None  # type: ignore[assignment]

# ── OpenCV + NumPy (optional — not available in Alpine Docker) ───────────────
try:
    import cv2
    import numpy as np
    _HAS_CV2 = True
except ImportError:
    cv2 = None  # type: ignore[assignment]
    np = None   # type: ignore[assignment]
    _HAS_CV2 = False

# ── httpx for async image downloads ─────────────────────────────────────────
try:
    import httpx
    _HAS_HTTPX = True
except ImportError:
    httpx = None  # type: ignore[assignment]
    _HAS_HTTPX = False

# ── Hook classifier (in-house) ──────────────────────────────────────────────
from app.services.analysis.hook_extractor import classify_hook


# ---------------------------------------------------------------------------
# Hook-type taxonomy mapping
#
# ``classify_hook`` (hook_extractor) returns one of 10 types:
#   curiosity, emotional, social_proof, storytelling, direct,
#   urgency, exclusivity, transformation, question, controversy
#
# ``generate_image_prompt`` / ``generate_caption_prompt`` only understand a
# narrower visual-hook vocabulary of 5 types. This map translates between them
# so an exotic hook type from caption analysis (e.g. ``exclusivity``) doesn't
# silently default to the generic ``emotional`` branch.
# ---------------------------------------------------------------------------

_HOOK_TYPE_TO_VISUAL: Dict[str, str] = {
    "curiosity":      "curiosity",
    "emotional":      "emotional",
    "social_proof":   "social_proof",
    "storytelling":   "emotional",       # narratives trigger emotion
    "direct":         "emotional",       # safe default
    "urgency":        "urgency",
    "exclusivity":    "aspirational",    # VIP / scarcity = elevated status
    "transformation": "aspirational",    # before/after = aspiration
    "question":       "curiosity",       # questions create curiosity gaps
    "controversy":    "curiosity",       # bold claims create curiosity gaps
}


def _resolve_hook_type(post_data: Optional[Dict[str, Any]], explicit: Optional[str]) -> str:
    """
    Decide the visual-hook bucket for prompt generation.

    Priority order:
        1. ``explicit`` argument (caller's override)              → returned as-is
        2. ``post_data["hook_type"]`` if present (pre-classified) → mapped
        3. ``classify_hook(post_data["caption"])`` (live run)     → mapped
        4. ``"emotional"`` (safe default)
    """
    if explicit:
        return explicit

    if post_data:
        pre = post_data.get("hook_type")
        if isinstance(pre, str) and pre:
            return _HOOK_TYPE_TO_VISUAL.get(pre, pre)

        caption = post_data.get("caption") or ""
        if caption:
            classified, _confidence = classify_hook(caption)
            return _HOOK_TYPE_TO_VISUAL.get(classified, "emotional")

    return "emotional"


# ---------------------------------------------------------------------------
# Module-level helper
# ---------------------------------------------------------------------------

def _compute_brightness(img: "Image.Image") -> float:
    """Return perceptual brightness 0.0–1.0 from grayscale mean."""
    if not _HAS_PIL:
        return 0.5
    gray = img.convert("L")
    stat = ImageStat.Stat(gray)
    return stat.mean[0] / 255.0


# ---------------------------------------------------------------------------
# Main analyzer class
# ---------------------------------------------------------------------------

class InstagramVisualAnalyzer:
    """
    Analyze Instagram post images and produce structured intelligence.

    All public async methods are safe to call concurrently via asyncio.gather.
    Synchronous helper methods may be called independently when an
    ``Image.Image`` object is already available.
    """

    # Default HTTP headers for image downloads
    _DOWNLOAD_HEADERS: Dict[str, str] = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.instagram.com/",
    }

    # ── Color name mapping ───────────────────────────────────────────────────

    @staticmethod
    def _rgb_to_hex(r: int, g: int, b: int) -> str:
        return f"#{r:02x}{g:02x}{b:02x}"

    @staticmethod
    def _name_color(r: int, g: int, b: int) -> str:
        """Map an RGB triplet to a human-readable color zone name."""
        # Normalise to 0-1
        rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
        max_c = max(rf, gf, bf)
        min_c = min(rf, gf, bf)
        delta = max_c - min_c

        # Achromatic checks first
        if max_c < 0.15:
            return "black"
        if min_c > 0.80:
            return "white"
        if delta < 0.10:
            return "gray"

        # Hue calculation (degrees 0-360)
        if delta == 0:
            hue = 0.0
        elif max_c == rf:
            hue = 60.0 * (((gf - bf) / delta) % 6)
        elif max_c == gf:
            hue = 60.0 * (((bf - rf) / delta) + 2)
        else:
            hue = 60.0 * (((rf - gf) / delta) + 4)

        saturation = delta / max_c if max_c else 0.0

        if saturation < 0.15:
            if rf > 0.7 and gf > 0.6 and bf > 0.4:
                return "beige"
            if rf > 0.4 and gf > 0.25 and bf > 0.1 and rf > gf > bf:
                return "brown"
            return "gray"

        # Hue-based naming
        if hue < 15 or hue >= 345:
            return "red"
        if hue < 40:
            return "orange"
        if hue < 70:
            return "yellow"
        if hue < 160:
            return "green"
        if hue < 200:
            return "cyan" if saturation > 0.4 else "blue"
        if hue < 260:
            return "blue"
        if hue < 290:
            return "purple"
        if hue < 345:
            if saturation > 0.4 and max_c > 0.5:
                return "pink"
            return "purple"
        return "red"

    # ── Color palette names ──────────────────────────────────────────────────

    @staticmethod
    def _palette_name(color_names: List[str]) -> str:
        """Derive a palette descriptor from a list of color zone names."""
        counts: Dict[str, int] = {}
        for name in color_names:
            counts[name] = counts.get(name, 0) + 1

        top = sorted(counts, key=lambda k: -counts[k])[:3]
        top_set = set(top)

        if top_set <= {"black", "white", "gray"}:
            return "monochrome"
        if top_set <= {"black", "gray"} or (len(top) == 1 and top[0] in {"black", "gray"}):
            return "dark_neutral"
        if "white" in top_set and "gray" in top_set:
            return "light_neutral"
        if top_set <= {"beige", "brown", "orange", "yellow"}:
            return "earth_tones"
        if top_set <= {"pink", "purple"}:
            return "romantic_pastels"
        if "blue" in top_set and "white" in top_set:
            return "cool_clean"
        if "red" in top_set and len(top) == 1:
            return "bold_accent"
        if "green" in top_set:
            return "natural_fresh"
        if "yellow" in top_set or "orange" in top_set:
            return "warm_vibrant"
        if "pink" in top_set:
            return "feminine_soft"
        if "blue" in top_set or "purple" in top_set:
            return "cool_elegant"
        return "mixed_eclectic"

    # ── Dominant color extraction ────────────────────────────────────────────

    def _extract_dominant_colors(
        self,
        img: "Image.Image",
        n_colors: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Extract dominant colors using Pillow's quantize (k-means approximation).

        Returns a list sorted by percentage descending, each item:
            {hex, rgb, percentage, name}
        """
        if not _HAS_PIL:
            return []

        # Resize for speed; strip alpha
        thumb = img.copy()
        thumb.thumbnail((150, 150), Image.LANCZOS)
        thumb = thumb.convert("RGB")

        total_px = thumb.width * thumb.height
        if total_px == 0:
            return []

        # Quantize to n_colors palette buckets (MEDIANCUT = k-means approximation)
        quantized = thumb.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT)
        palette_data = quantized.getpalette()  # flat list [r,g,b, r,g,b, ...]

        # Count pixels per palette index
        pixel_counts: Dict[int, int] = {}
        for idx in quantized.getdata():
            pixel_counts[idx] = pixel_counts.get(idx, 0) + 1

        results: List[Dict[str, Any]] = []
        for idx, count in pixel_counts.items():
            r = palette_data[idx * 3]
            g = palette_data[idx * 3 + 1]
            b = palette_data[idx * 3 + 2]
            results.append({
                "hex":        self._rgb_to_hex(r, g, b),
                "rgb":        [r, g, b],
                "percentage": round(count / total_px * 100, 2),
                "name":       self._name_color(r, g, b),
            })

        results.sort(key=lambda x: -x["percentage"])
        return results[:n_colors]

    # ── Visual style classifier ──────────────────────────────────────────────

    def _classify_visual_style(
        self,
        img: "Image.Image",
        colors: List[Dict],
        is_dark: bool,
    ) -> str:
        """
        Classify the overall visual style of the image.

        Returns one of:
            luxury_dark | luxury_light | minimal_clean | bold_colorful |
            muted_aesthetic | neon_urban | warm_lifestyle | cool_professional |
            vintage_retro | editorial_fashion
        """
        brightness = _compute_brightness(img)

        # Weighted average saturation across dominant colors
        if colors:
            avg_sat = sum(
                self._saturation_from_rgb(*c["rgb"]) * (c["percentage"] / 100.0)
                for c in colors
            )
        else:
            avg_sat = 0.3

        color_names = [c["name"] for c in colors]
        has_neon   = any(n in {"cyan"} for n in color_names) and avg_sat > 0.7
        has_warm   = sum(1 for n in color_names if n in {"red", "orange", "yellow", "brown"}) >= 2
        has_cool   = sum(1 for n in color_names if n in {"blue", "cyan", "purple"}) >= 2
        is_mono    = all(n in {"black", "white", "gray"} for n in color_names[:3])
        is_muted   = avg_sat < 0.25
        is_vibrant = avg_sat > 0.55
        is_neutral = is_mono or (avg_sat < 0.18 and brightness > 0.5)

        if has_neon and is_dark:
            return "neon_urban"
        if is_dark and is_mono:
            return "luxury_dark"
        if not is_dark and is_mono and brightness > 0.75:
            return "minimal_clean"
        if not is_dark and is_neutral and brightness > 0.80:
            return "luxury_light"
        if is_vibrant and not is_dark:
            return "bold_colorful"
        if is_muted and not is_dark:
            return "muted_aesthetic"
        if has_warm and brightness > 0.45:
            return "warm_lifestyle"
        if has_cool and not is_dark:
            return "cool_professional"
        if avg_sat < 0.35 and brightness < 0.45:
            return "vintage_retro"
        return "editorial_fashion"

    @staticmethod
    def _saturation_from_rgb(r: int, g: int, b: int) -> float:
        """Return HSL saturation (0–1) from an RGB triplet."""
        rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
        max_c, min_c = max(rf, gf, bf), min(rf, gf, bf)
        delta = max_c - min_c
        lightness = (max_c + min_c) / 2.0
        if delta == 0:
            return 0.0
        denom = 1.0 - abs(2.0 * lightness - 1.0)
        return delta / denom if denom != 0 else 0.0

    # ── Aesthetic category detector ──────────────────────────────────────────

    def _detect_aesthetic_category(
        self,
        img: "Image.Image",
        colors: List[Dict],
        visual_style: str,
    ) -> str:
        """
        Map visual style + color profile to an Instagram aesthetic category.

        Returns one of 12 categories:
            luxury_fashion | streetwear | minimal_skincare | gym_fitness |
            influencer_lifestyle | premium_commercial | ugc_authentic |
            dark_cinematic | modern_startup | heritage_brand | meme_humor |
            editorial_art
        """
        brightness = _compute_brightness(img)
        is_dark    = brightness < 0.40

        if visual_style == "luxury_dark":
            return "dark_cinematic"
        if visual_style == "luxury_light":
            return "luxury_fashion"
        if visual_style == "minimal_clean":
            white_pct = sum(c["percentage"] for c in colors if c["name"] == "white")
            return "minimal_skincare" if white_pct > 40 else "modern_startup"
        if visual_style == "bold_colorful":
            return "streetwear"
        if visual_style == "muted_aesthetic":
            return "influencer_lifestyle"
        if visual_style == "neon_urban":
            return "streetwear"
        if visual_style == "warm_lifestyle":
            return "influencer_lifestyle"
        if visual_style == "cool_professional":
            return "premium_commercial"
        if visual_style == "vintage_retro":
            return "heritage_brand"
        if visual_style == "editorial_fashion":
            return "editorial_art"

        # Fallback
        if is_dark:
            return "dark_cinematic"
        if brightness > 0.75:
            return "ugc_authentic"
        return "premium_commercial"

    # ── Composition detector ─────────────────────────────────────────────────

    def _detect_composition(self, img: "Image.Image") -> str:
        """
        Heuristic composition detection based on aspect ratio and
        quadrant brightness distribution.

        Returns one of:
            center_focused | rule_of_thirds | full_bleed | split_layout |
            flat_lay | portrait_close_up | wide_establishing
        """
        if not _HAS_PIL:
            return "center_focused"

        w, h = img.size
        aspect = w / h if h else 1.0

        if aspect > 1.6:
            return "wide_establishing"
        if aspect < 0.65:
            return "portrait_close_up"

        gray    = img.convert("L")
        half_w  = w // 2
        half_h  = h // 2

        def quad_brightness(x1: int, y1: int, x2: int, y2: int) -> float:
            crop = gray.crop((x1, y1, x2, y2))
            stat = ImageStat.Stat(crop)
            return stat.mean[0] / 255.0

        tl      = quad_brightness(0,      0,      half_w, half_h)
        tr      = quad_brightness(half_w, 0,      w,      half_h)
        bl      = quad_brightness(0,      half_h, half_w, h)
        br      = quad_brightness(half_w, half_h, w,      h)
        center  = quad_brightness(w // 4, h // 4, 3 * w // 4, 3 * h // 4)
        overall = _compute_brightness(img)

        brightness_range = max(tl, tr, bl, br) - min(tl, tr, bl, br)

        # Uniform brightness → flat lay
        if brightness_range < 0.08:
            return "flat_lay"

        # Strong center pop → center focused
        edge_avg = (tl + tr + bl + br) / 4.0
        if abs(center - edge_avg) > 0.18:
            return "center_focused"

        # High contrast split
        lr_diff = abs((tl + bl) / 2.0 - (tr + br) / 2.0)
        tb_diff = abs((tl + tr) / 2.0 - (bl + br) / 2.0)
        if lr_diff > 0.20 or tb_diff > 0.20:
            return "split_layout"

        # Square, bright → full bleed
        if 0.85 <= aspect <= 1.15 and overall > 0.65:
            return "full_bleed"

        return "rule_of_thirds"

    # ── Lighting detector ────────────────────────────────────────────────────

    def _detect_lighting(
        self,
        brightness: float,
        contrast: float,
        is_dark: bool,
    ) -> str:
        """
        Classify lighting conditions from computed brightness + contrast.

        Returns one of:
            studio_bright | golden_hour | dark_cinematic | natural_daylight |
            neon_artificial | soft_diffused | high_key | low_key
        """
        if brightness > 0.82:
            return "high_key"
        if brightness < 0.25:
            return "low_key"
        if is_dark and contrast > 0.55:
            return "dark_cinematic"
        if is_dark and contrast < 0.40:
            return "neon_artificial"
        if brightness > 0.70 and contrast > 0.50:
            return "studio_bright"
        if 0.45 <= brightness <= 0.70 and contrast < 0.40:
            return "soft_diffused"
        if 0.50 <= brightness <= 0.75 and contrast >= 0.40:
            return "golden_hour"
        if 0.45 <= brightness <= 0.70:
            return "natural_daylight"
        return "soft_diffused"

    # ── Color mood ───────────────────────────────────────────────────────────

    def _color_mood(self, colors: List[Dict]) -> str:
        """
        Derive an emotional color mood from the dominant palette.

        Returns one of:
            warm_inviting | cool_confident | neutral_sophisticated |
            vibrant_energetic | dark_mysterious | pastel_gentle
        """
        if not colors:
            return "neutral_sophisticated"

        names = [c["name"] for c in colors]
        total = len(names)

        warm_count    = sum(1 for n in names if n in {"red", "orange", "yellow", "brown", "beige", "pink"})
        cool_count    = sum(1 for n in names if n in {"blue", "cyan", "purple"})
        neutral_count = sum(1 for n in names if n in {"black", "white", "gray"})
        dark_count    = sum(1 for n in names if n == "black")

        if dark_count / total > 0.5:
            return "dark_mysterious"
        if neutral_count / total > 0.6:
            return "neutral_sophisticated"

        avg_sat = sum(self._saturation_from_rgb(*c["rgb"]) for c in colors) / total

        if avg_sat > 0.60:
            return "vibrant_energetic"

        if warm_count > cool_count:
            return "pastel_gentle" if avg_sat < 0.30 else "warm_inviting"

        if cool_count > warm_count:
            return "cool_confident"

        if avg_sat < 0.25:
            return "pastel_gentle"

        return "neutral_sophisticated"

    # ── PIL-only analysis helpers ────────────────────────────────────────────

    @staticmethod
    def _pil_contrast(img: "Image.Image") -> float:
        """Return normalised contrast score (0–1) via grayscale std-dev."""
        if not _HAS_PIL:
            return 0.5
        gray = img.convert("L")
        stat = ImageStat.Stat(gray)
        return min(stat.stddev[0] / 128.0, 1.0)

    @staticmethod
    def _pil_saturation_level(img: "Image.Image") -> str:
        """Return 'low' | 'medium' | 'high' based on HSV S-channel mean."""
        if not _HAS_PIL:
            return "medium"
        try:
            hsv  = img.convert("HSV")
            stat = ImageStat.Stat(hsv)
            sat_mean = stat.mean[1] / 255.0  # S channel
        except Exception:
            return "medium"
        if sat_mean < 0.20:
            return "low"
        if sat_mean < 0.50:
            return "medium"
        return "high"

    # ── CV2-only analysis helpers ────────────────────────────────────────────

    @staticmethod
    def _cv2_edge_density(img: "Image.Image") -> float:
        """Return edge density 0–1 (requires cv2)."""
        if not _HAS_CV2:
            return 0.5
        arr   = np.array(img.convert("L"))
        edges = cv2.Canny(arr, 50, 150)
        return float(np.count_nonzero(edges)) / edges.size

    @staticmethod
    def _cv2_rule_of_thirds(img: "Image.Image") -> float:
        """
        Score content alignment with rule-of-thirds intersections. Returns 0–1.
        """
        if not _HAS_CV2:
            return 0.5
        arr   = np.array(img.convert("L"))
        h, w  = arr.shape
        edges = cv2.Canny(arr, 50, 150).astype(np.float32)
        radius = max(w, h) // 10
        pts = [
            (w // 3, h // 3), (2 * w // 3, h // 3),
            (w // 3, 2 * h // 3), (2 * w // 3, 2 * h // 3),
        ]
        score = 0.0
        for cx, cy in pts:
            x1, y1 = max(0, cx - radius), max(0, cy - radius)
            x2, y2 = min(w, cx + radius), min(h, cy + radius)
            roi    = edges[y1:y2, x1:x2]
            score += float(np.mean(roi)) / 255.0
        return score / 4.0

    @staticmethod
    def _cv2_blur_score(img: "Image.Image") -> float:
        """Return focus/sharpness 0–1 via Laplacian variance (requires cv2)."""
        if not _HAS_CV2:
            return 0.5
        arr     = np.array(img.convert("L"))
        lap_var = cv2.Laplacian(arr, cv2.CV_64F).var()
        return min(float(lap_var) / 500.0, 1.0)

    # ── Auxiliary style classifiers ──────────────────────────────────────────

    @staticmethod
    def _infer_editing_style(
        visual_style: str,
        brightness: float,
        contrast: float,
        sat_level: str,
    ) -> str:
        """
        Derive the likely post-processing / editing style.

        Returns one of:
            clean_minimal | high_contrast_dramatic | film_grain | vsco_faded |
            bright_airy | dark_moody | neon_pop | natural_unedited
        """
        if visual_style in {"luxury_dark", "neon_urban"}:
            return "dark_moody" if contrast > 0.5 else "neon_pop"
        if visual_style == "minimal_clean":
            return "clean_minimal"
        if visual_style == "luxury_light":
            return "bright_airy"
        if visual_style == "muted_aesthetic":
            return "vsco_faded"
        if visual_style == "vintage_retro":
            return "film_grain"
        if visual_style == "bold_colorful":
            return "neon_pop"
        if sat_level == "low" and brightness > 0.5:
            return "vsco_faded"
        if brightness > 0.72 and sat_level in {"low", "medium"}:
            return "bright_airy"
        if contrast > 0.60:
            return "high_contrast_dramatic"
        return "natural_unedited"

    @staticmethod
    def _infer_design_complexity(
        contrast: float,
        sat_level: str,
        colors: List[Dict],
    ) -> str:
        """Return 'simple' | 'moderate' | 'complex'."""
        n_distinct = len({c["name"] for c in colors})
        if n_distinct <= 2 and contrast < 0.35:
            return "simple"
        if n_distinct >= 5 or contrast > 0.65:
            return "complex"
        return "moderate"

    # ── Primary public method ────────────────────────────────────────────────

    async def analyze_image_url(
        self,
        image_url: str,
        *,
        session: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Download *image_url* and return a full visual analysis dict.

        Parameters
        ----------
        image_url:
            Publicly accessible image URL.
        session:
            Optional existing ``httpx.AsyncClient`` to reuse.  A new client
            is created when not provided.

        Returns
        -------
        dict with keys: success, url, dominant_colors, color_palette_name,
        brightness, contrast_ratio, saturation_level, is_dark_theme,
        is_high_contrast, aesthetic_category, visual_style, composition_style,
        lighting_style, color_mood, editing_style, design_complexity.
        On failure: {success: False, url: ..., error: ...}.
        """
        if not _HAS_PIL:
            return {
                "success": False,
                "url":     image_url,
                "error":   "Pillow is not installed — cannot analyze images.",
            }
        if not _HAS_HTTPX:
            return {
                "success": False,
                "url":     image_url,
                "error":   "httpx is not installed — cannot download images.",
            }

        try:
            raw_bytes = await self._download_image(image_url, session=session)
            img       = Image.open(io.BytesIO(raw_bytes)).convert("RGB")

            brightness = _compute_brightness(img)
            contrast   = self._pil_contrast(img)
            is_dark    = brightness < 0.40
            is_light   = brightness > 0.65
            sat_level  = self._pil_saturation_level(img)

            dominant_colors = self._extract_dominant_colors(img, n_colors=5)
            color_names     = [c["name"] for c in dominant_colors]
            palette_name    = self._palette_name(color_names)

            visual_style       = self._classify_visual_style(img, dominant_colors, is_dark)
            aesthetic_category = self._detect_aesthetic_category(img, dominant_colors, visual_style)
            composition_style  = self._detect_composition(img)
            lighting_style     = self._detect_lighting(brightness, contrast, is_dark)
            color_mood_val     = self._color_mood(dominant_colors)
            editing_style      = self._infer_editing_style(visual_style, brightness, contrast, sat_level)
            design_complexity  = self._infer_design_complexity(contrast, sat_level, dominant_colors)

            result: Dict[str, Any] = {
                "success":            True,
                "url":                image_url,
                "dominant_colors":    dominant_colors,
                "color_palette_name": palette_name,
                "brightness":         round(brightness, 4),
                "contrast_ratio":     round(contrast, 4),
                "saturation_level":   sat_level,
                "is_dark_theme":      is_dark,
                "is_high_contrast":   contrast > 0.55,
                "aesthetic_category": aesthetic_category,
                "visual_style":       visual_style,
                "composition_style":  composition_style,
                "lighting_style":     lighting_style,
                "color_mood":         color_mood_val,
                "editing_style":      editing_style,
                "design_complexity":  design_complexity,
            }

            # Optional cv2 enrichment
            if _HAS_CV2:
                result["edge_density"]             = round(self._cv2_edge_density(img), 4)
                result["composition_thirds_score"] = round(self._cv2_rule_of_thirds(img), 4)
                result["blur_score"]               = round(self._cv2_blur_score(img), 4)

            # ── Hybrid merge with Gemini vision (Stage E) ────────────────────
            # The heuristics above produce solid ground-truth numerics (hex
            # codes, brightness, contrast).  Gemini gives us higher-level
            # concepts the heuristics can only guess at: brand archetype,
            # target emotion, psychological triggers, subjects in frame,
            # specific recreation directives.
            #
            # When Gemini is available and returns success, its conceptual
            # fields override the heuristic guesses.  When it fails or no
            # API key is configured, the heuristic result ships as-is.
            try:
                from app.services.intelligence.vision_extractor import VisionExtractor
                vx = VisionExtractor()
                if vx.available:
                    vision_fp = await vx.extract(image_url)
                    if vision_fp.get("success"):
                        # Override concept fields with the model's view
                        for key in (
                            "visual_style",
                            "aesthetic_category",
                            "composition_style",
                            "lighting_style",
                            "color_palette_name",
                        ):
                            v = vision_fp.get(key)
                            if v:
                                result[key] = v
                        # Add Gemini-only fields the heuristics can't produce
                        result["brand_archetype"]         = vision_fp.get("brand_archetype", "")
                        result["target_emotion"]          = vision_fp.get("target_emotion", "")
                        result["psychological_triggers"]  = vision_fp.get("psychological_triggers", [])
                        result["subjects"]                = vision_fp.get("subjects", [])
                        result["key_visual_elements"]     = vision_fp.get("key_visual_elements", [])
                        result["recreation_directives"]   = vision_fp.get("recreation_directives", "")
                        result["fingerprint_text"]        = vision_fp.get("fingerprint_text", "")
                        result["vision_source"]           = "gemini"
                    else:
                        result["vision_source"] = "heuristic_only"
                        result["vision_error"]  = vision_fp.get("error", "")
                else:
                    result["vision_source"] = "heuristic_only"
            except Exception as exc:
                # Never let vision-merge failure poison the heuristic result.
                result["vision_source"] = "heuristic_only"
                result["vision_error"]  = str(exc)

            return result

        except Exception as exc:
            return {
                "success": False,
                "url":     image_url,
                "error":   str(exc),
            }

    async def _download_image(
        self,
        url: str,
        *,
        session: Optional[Any] = None,
    ) -> bytes:
        """Download *url* and return raw bytes.  Reuses *session* if provided."""
        timeout = httpx.Timeout(connect=10.0, read=20.0, write=10.0, pool=5.0)
        if session is not None:
            response = await session.get(
                url,
                headers=self._DOWNLOAD_HEADERS,
                timeout=timeout,
                follow_redirects=True,
            )
            response.raise_for_status()
            return response.content

        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(url, headers=self._DOWNLOAD_HEADERS)
            response.raise_for_status()
            return response.content

    # ── Prompt generators ────────────────────────────────────────────────────

    def generate_image_prompt(
        self,
        analysis: Dict[str, Any],
        *,
        post_data: Optional[Dict[str, Any]] = None,
        niche: str = "fashion",
        hook_type: Optional[str] = None,
        username: str = "",
    ) -> str:
        """
        Build a detailed Midjourney/DALL-E style prompt from a visual analysis dict.

        Parameters
        ----------
        analysis:   Result from ``analyze_image_url``.
        post_data:  Optional original post dict.  When provided, the post's
                    caption is used to infer ``hook_type`` automatically via
                    ``classify_hook``.  Also used to derive ``username`` and
                    ``niche`` fallbacks if not explicitly given.
        niche:      Brand niche, e.g. "fashion", "skincare", "fitness".
        hook_type:  Explicit visual-hook override — "emotional",
                    "aspirational", "urgency", "curiosity", "social_proof".
                    When ``None``, derived from ``post_data``.
        username:   Optional competitor handle for context.

        Returns
        -------
        A complete 100-200 word Midjourney/DALL-E prompt string.
        """
        # ── Resolve hook + username from post_data when not explicitly passed
        resolved_hook = _resolve_hook_type(post_data, hook_type)
        if not username and post_data:
            username = str(post_data.get("username") or "")
        aesthetic    = analysis.get("aesthetic_category", "premium_commercial")
        visual_style = analysis.get("visual_style", "editorial_fashion")
        lighting     = analysis.get("lighting_style", "natural_daylight")
        composition  = analysis.get("composition_style", "rule_of_thirds")
        color_mood   = analysis.get("color_mood", "neutral_sophisticated")
        palette      = analysis.get("color_palette_name", "mixed_eclectic")
        editing      = analysis.get("editing_style", "natural_unedited")
        complexity   = analysis.get("design_complexity", "moderate")
        is_dark      = analysis.get("is_dark_theme", False)

        dominant_colors = analysis.get("dominant_colors", [])
        hex_list = ", ".join(c["hex"] for c in dominant_colors[:3]) if dominant_colors else "#ffffff"

        style_desc_map = {
            "luxury_dark":       "ultra-luxury dark aesthetic with deep shadows and rich textures",
            "luxury_light":      "luxury light aesthetic with airy whites and refined minimalism",
            "minimal_clean":     "clean minimalist composition with generous negative space",
            "bold_colorful":     "bold high-saturation colorful composition with strong graphic energy",
            "muted_aesthetic":   "muted desaturated color palette with soft dreamy atmosphere",
            "neon_urban":        "neon-accented urban aesthetic with electric color contrasts",
            "warm_lifestyle":    "warm inviting lifestyle composition bathed in golden tones",
            "cool_professional": "cool-toned professional imagery with polished commercial finish",
            "vintage_retro":     "vintage-inspired retro aesthetic with film-grain texture and faded tones",
            "editorial_fashion": "high-fashion editorial composition with avant-garde styling",
        }
        style_desc = style_desc_map.get(
            visual_style, "professional Instagram-ready composition"
        )

        lighting_map = {
            "studio_bright":   "Shot in a professional studio with bright even lighting",
            "golden_hour":     "Bathed in warm golden-hour sunlight with long soft shadows",
            "dark_cinematic":  "Dramatic cinematic lighting with deep shadows and selective highlights",
            "natural_daylight": "Lit by soft diffused natural daylight",
            "neon_artificial": "Illuminated by vivid neon artificial light sources",
            "soft_diffused":   "Soft diffused light with no harsh shadows",
            "high_key":        "High-key bright lighting with minimal shadows",
            "low_key":         "Low-key moody lighting emphasising shadows",
        }
        lighting_desc = lighting_map.get(lighting, "professionally lit")

        comp_map = {
            "center_focused":    "Subject centered with bokeh background",
            "rule_of_thirds":    "Subject placed along rule-of-thirds intersection for dynamic balance",
            "full_bleed":        "Full-bleed composition filling the entire frame",
            "split_layout":      "Split-panel layout contrasting two visual zones",
            "flat_lay":          "Clean flat-lay product arrangement shot from directly above",
            "portrait_close_up": "Intimate portrait close-up shot in vertical format",
            "wide_establishing": "Wide establishing shot with environmental context",
        }
        comp_desc = comp_map.get(composition, "balanced composition")

        niche_map = {
            "fashion":  "Featuring high-fashion apparel with model in editorial pose. Luxury brand feel.",
            "skincare": "Showcasing skincare products on clean marble surface. Minimal clutter.",
            "fitness":  "Athletic body in dynamic motion or powerful static pose. Energy and strength.",
            "food":     "Gourmet food styling with props and garnishes. Appetite-driven lighting.",
            "travel":   "Aspirational destination scenery with lifestyle subject integration.",
            "beauty":   "Close-up beauty shot with flawless skin and makeup artistry.",
            "home":     "Interior lifestyle shot with styled living space and ambient light.",
        }
        niche_desc = niche_map.get(niche.lower(), f"{niche.capitalize()} lifestyle content.")

        hook_map = {
            "emotional":    "Evoke genuine emotion — eyes making direct camera contact, authentic expression.",
            "aspirational": "Aspirational imagery suggesting an elevated desirable lifestyle.",
            "urgency":      "Visual tension and energy suggesting immediacy and FOMO.",
            "curiosity":    "Partially revealed subject or unusual angle sparking viewer curiosity.",
            "social_proof": "Group social scene or testimonial-style authentic documentation.",
        }
        hook_desc = hook_map.get(resolved_hook, "Compelling visual storytelling.")

        attribution = f" Inspired by @{username} visual style." if username else ""

        prompt = (
            f"Create a {aesthetic.replace('_', ' ')} Instagram post image. "
            f"{style_desc}. "
            f"{lighting_desc}. "
            f"Color palette: {palette.replace('_', ' ')} tones ({hex_list}). "
            f"Color mood: {color_mood.replace('_', ' ')}. "
            f"{comp_desc}. "
            f"Editing style: {editing.replace('_', ' ')}. "
            f"Design complexity: {complexity}. "
            f"{'Dark-themed image with rich blacks and shadows. ' if is_dark else ''}"
            f"{niche_desc} "
            f"{hook_desc}"
            f"{attribution} "
            f"Technical specs: Shot on Sony A7IV, 50mm f/1.8 lens. "
            f"9:16 aspect ratio. Instagram-optimized. "
            f"Ultra-high resolution, photorealistic, award-winning photography quality."
        )

        return prompt.strip()

    def generate_caption_prompt(
        self,
        analysis: Dict[str, Any],
        *,
        post_data: Optional[Dict[str, Any]] = None,
        niche: str = "fashion",
        hook_type: Optional[str] = None,
    ) -> str:
        """
        Generate a copywriting prompt for recreating the caption style of a
        competitor post.

        Parameters
        ----------
        analysis:   Result from ``analyze_image_url``.
        post_data:  Optional original post dict.  When provided, the post's
                    caption is used to infer ``hook_type`` automatically via
                    ``classify_hook``.
        niche:      Brand/content niche.
        hook_type:  Explicit visual-hook override — "emotional",
                    "aspirational", "urgency", "curiosity", "social_proof".
                    When ``None``, derived from ``post_data``.

        Returns
        -------
        A structured copywriting prompt string.
        """
        resolved_hook = _resolve_hook_type(post_data, hook_type)
        aesthetic  = analysis.get("aesthetic_category", "premium_commercial")
        color_mood = analysis.get("color_mood", "neutral_sophisticated")
        is_dark    = analysis.get("is_dark_theme", False)

        tone_map = {
            "luxury_fashion":       "sophisticated, aspirational, understated luxury",
            "streetwear":           "edgy, direct, community-driven street culture",
            "minimal_skincare":     "clean, science-backed, gentle reassurance",
            "gym_fitness":          "motivational, high-energy, challenge-oriented",
            "influencer_lifestyle": "relatable, personal, story-driven, FOMO-triggering",
            "premium_commercial":   "professional, benefit-led, authoritative",
            "ugc_authentic":        "raw, authentic, peer-to-peer, conversational",
            "dark_cinematic":       "dramatic, poetic, introspective, bold",
            "modern_startup":       "innovative, problem-solving, forward-thinking",
            "heritage_brand":       "nostalgic, trust-building, legacy-focused",
            "meme_humor":           "witty, shareable, culturally relevant, self-aware",
            "editorial_art":        "artistic, conceptual, thought-provoking",
        }
        tone = tone_map.get(aesthetic, "engaging and brand-appropriate")

        hook_opening_map = {
            "emotional":    "Open with a relatable emotional statement or personal confession.",
            "aspirational": "Open with a bold aspirational vision statement.",
            "urgency":      "Open with urgency — limited time, scarcity, or deadline.",
            "curiosity":    "Open with a surprising question or counterintuitive statement.",
            "social_proof": "Open with a social proof signal — numbers, community, or testimonial.",
        }
        hook_opening = hook_opening_map.get(resolved_hook, "Open with a compelling hook.")
        mood_note    = "Use darker, more dramatic language to match the visual mood." if is_dark else ""

        prompt = (
            f"Write an Instagram caption for a {niche} brand post in the "
            f"{aesthetic.replace('_', ' ')} aesthetic.\n\n"
            f"Tone: {tone}.\n"
            f"Color/visual mood: {color_mood.replace('_', ' ')}. {mood_note}\n\n"
            f"Structure:\n"
            f"1. Hook (1 sentence): {hook_opening}\n"
            f"2. Value / Story (2-3 sentences): Connect the visual to a desire, problem, or aspiration "
            f"relevant to the {niche} audience.\n"
            f"3. Soft CTA (1 sentence): Invite engagement without hard-selling.\n"
            f"4. Hashtags: 5-8 relevant hashtags blending niche, audience, and trending terms "
            f"(mix Arabic and English if targeting MENA audiences).\n\n"
            f"Constraints: Under 220 words. No em-dashes. Brand voice is {tone}. "
            f"Must feel native to Instagram, not like an ad."
        )

        return prompt.strip()

    def generate_recreation_brief(
        self,
        analysis: Dict[str, Any],
        *,
        post_data: Optional[Dict[str, Any]] = None,
        niche: str = "fashion",
    ) -> str:
        """
        Generate a detailed step-by-step production brief for recreating
        a competitor's top-performing post.

        Parameters
        ----------
        analysis:   Result from ``analyze_image_url``.
        post_data:  Post metadata dict (shortcode, likes, caption, content_type…).
                    Optional — when missing, fallback defaults are used.
        niche:      Brand/content niche.

        Returns
        -------
        A formatted 8-step production brief string.
        """
        post = post_data or {}
        aesthetic    = analysis.get("aesthetic_category", "premium_commercial")
        visual_style = analysis.get("visual_style", "editorial_fashion")
        lighting     = analysis.get("lighting_style", "natural_daylight")
        composition  = analysis.get("composition_style", "rule_of_thirds")
        editing      = analysis.get("editing_style", "natural_unedited")
        color_mood   = analysis.get("color_mood", "neutral_sophisticated")
        palette_name = analysis.get("color_palette_name", "mixed_eclectic")
        brightness   = analysis.get("brightness", 0.5)
        contrast     = analysis.get("contrast_ratio", 0.5)
        is_dark      = analysis.get("is_dark_theme", False)

        dominant_colors = analysis.get("dominant_colors", [])
        hex_palette     = " | ".join(c["hex"] for c in dominant_colors[:5]) if dominant_colors else "N/A"

        content_type = post.get("content_type", "post")
        likes        = post.get("likes", 0)
        shortcode    = post.get("shortcode", "")
        caption_snip = str(post.get("caption", "") or "")[:120]

        format_map = {
            "carousel": "multi-slide carousel (up to 10 slides)",
            "reel":     "short-form video Reel (15-30 seconds)",
            "post":     "single static image post",
        }
        content_format = format_map.get(content_type, "Instagram post")

        lighting_equipment_map = {
            "studio_bright":   "2x large softboxes at 45 deg angles + white reflector panel.",
            "golden_hour":     "Shoot 30-60 min after sunrise or before sunset. Use a gold reflector.",
            "dark_cinematic":  "Single key light + black negative fill. No ambient fill.",
            "natural_daylight":"Shoot near a north-facing window or open shade. Avoid direct sun.",
            "neon_artificial": "RGB LED panels (purple + cyan) + practical neon prop lights.",
            "soft_diffused":   "Shoot overcast outdoors or use diffusion panel on speedlite.",
            "high_key":        "3-point studio setup with high power fill. Overexpose slightly.",
            "low_key":         "Single spot light. Black V-flats to kill all spill light.",
        }
        lighting_equipment = lighting_equipment_map.get(lighting, "Available natural light.")

        camera_map = {
            "portrait_close_up": "Sony A7IV + 85mm f/1.4. Shoot at f/1.8-2.0 for subject separation.",
            "wide_establishing": "Sony A7IV + 24mm f/2.8. Shoot at f/5.6 for environmental sharpness.",
            "flat_lay":          "Overhead arm rig + 50mm lens. Shoot at f/4.0 for full product sharpness.",
            "center_focused":    "Sony A7IV + 50mm f/1.8. Shoot at f/2.0-2.8.",
            "rule_of_thirds":    "Sony A7IV + 35mm f/1.8. Shoot at f/2.0-2.8.",
            "full_bleed":        "Sony A7IV + 35mm f/2.8. Fill the frame. Shoot at f/4.0.",
            "split_layout":      "Sony A7IV + 50mm f/1.8. Plan split in camera. Shoot at f/4.0.",
        }
        camera_settings = camera_map.get(composition, "Sony A7IV + 50mm f/1.8 at f/2.0.")

        edit_instructions_map = {
            "clean_minimal":          "Lightroom: Exposure +0.3, Dehaze -10, HSL desaturate all. Keep whites clean.",
            "high_contrast_dramatic": "Lightroom: Contrast +40, Highlights -40, Shadows +20, Clarity +20.",
            "film_grain":             "Add film grain (ISO 400 sim), fade blacks +15, desaturate reds/oranges.",
            "vsco_faded":             "Apply VSCO A4 or equivalent: fade blacks, muted greens, lifted shadows.",
            "bright_airy":            "Lightroom: Exposure +0.5, Shadows +30, Vibrance -10. Skin tones warm.",
            "dark_moody":             "Lightroom: Exposure -0.3, Contrast +30, Highlights -50, Shadows -20.",
            "neon_pop":               "HSL: boost cyans/magentas +40. Add color grading — shadows: purple.",
            "natural_unedited":       "Lightroom: minimal adjustments. Exposure 0, Temp +100, Vibrance +10.",
        }
        edit_instructions = edit_instructions_map.get(editing, "Color grade to match the original palette.")

        if content_type == "reel":
            production_note = (
                "Shoot 4K 60fps. Use slow-motion at 120fps for key moments. "
                "Edit to trending audio. First frame must be high-impact thumbnail. "
                "Target duration: 15-30 seconds for maximum completion rate."
            )
        elif content_type == "carousel":
            production_note = (
                "Slide 1: Hook visual. Slides 2-8: Value delivery or story. "
                "Final slide: CTA with save/share prompt. Maintain visual consistency."
            )
        else:
            production_note = (
                "Export at 1080x1080 (square) or 1080x1350 (portrait). "
                "Compress to < 8 MB. Sharpen slightly for Instagram compression."
            )

        brief = (
            "COMPETITOR POST RECREATION BRIEF\n"
            "=" * 54 + "\n\n"
            f"Reference Post  : instagram.com/p/{shortcode}/\n"
            f"Content Type    : {content_format}\n"
            f"Performance     : {likes:,} likes\n"
            f"Niche           : {niche.capitalize()}\n"
            f"Aesthetic       : {aesthetic.replace('_', ' ').title()}\n"
            f"Caption excerpt : \"{caption_snip}...\"\n\n"
            + "-" * 54 + "\n"
            "STEP 1 — CONCEPT & MOOD BOARD\n"
            + "-" * 54 + "\n"
            f"Visual style    : {visual_style.replace('_', ' ').title()}\n"
            f"Color mood      : {color_mood.replace('_', ' ').title()}\n"
            f"Palette name    : {palette_name.replace('_', ' ').title()}\n"
            f"Hex palette     : {hex_palette}\n"
            f"Dark theme      : {'Yes' if is_dark else 'No'}\n"
            f"Brightness      : {brightness:.0%}  |  Contrast: {contrast:.0%}\n\n"
            "Collect 5-7 reference images matching this aesthetic.\n"
            "Build a mood board in Canva or Milanote before shooting.\n\n"
            + "-" * 54 + "\n"
            "STEP 2 — LOCATION & SET DESIGN\n"
            + "-" * 54 + "\n"
            f"Composition style: {composition.replace('_', ' ').title()}\n"
            f"Choose a location that supports a {composition.replace('_', ' ')} framing.\n"
            + (
                "Use dark textured backgrounds (marble, velvet, concrete).\n"
                if is_dark else
                "Use clean bright surfaces (white marble, light wood, linen).\n"
            )
            + f"Prepare props matching palette: {hex_palette}.\n"
            "Remove all visual clutter outside the intended frame.\n\n"
            + "-" * 54 + "\n"
            "STEP 3 — LIGHTING SETUP\n"
            + "-" * 54 + "\n"
            f"Lighting style  : {lighting.replace('_', ' ').title()}\n"
            f"Equipment       : {lighting_equipment}\n"
            + (
                "Target exposure : Underexpose slightly (-0.3 EV) for dark mood.\n"
                if is_dark else
                "Target exposure : Expose for highlights, recover shadows in post.\n"
            )
            + "Shoot a test frame and review histogram before starting.\n\n"
            + "-" * 54 + "\n"
            "STEP 4 — CAMERA & TECHNICAL SETTINGS\n"
            + "-" * 54 + "\n"
            f"{camera_settings}\n"
            "Shoot in RAW. ISO: 100-400. Use back-button focus.\n"
            f"Shoot minimum 50 frames per setup.\n"
            f"Production note: {production_note}\n\n"
            + "-" * 54 + "\n"
            "STEP 5 — EDITING & COLOR GRADING\n"
            + "-" * 54 + "\n"
            f"Editing style   : {editing.replace('_', ' ').title()}\n"
            f"Instructions    : {edit_instructions}\n"
            f"Reference hex   : {hex_palette}\n"
            "Match dominant color to competitor palette using HSL sliders.\n"
            "Export: sRGB color space, maximum quality JPEG.\n\n"
            + "-" * 54 + "\n"
            "STEP 6 — CAPTION & COPY\n"
            + "-" * 54 + "\n"
            "Use generate_caption_prompt() output for this analysis.\n"
            "A/B test two hook variations. Post at peak audience time.\n"
            "Include 5-8 hashtags. First comment: additional hashtag cluster.\n\n"
            + "-" * 54 + "\n"
            "STEP 7 — PUBLISHING CHECKLIST\n"
            + "-" * 54 + "\n"
            "[ ] Image/video at correct dimensions for content type\n"
            "[ ] Caption proofread — no typos, correct @ tags\n"
            "[ ] Location tag added if relevant\n"
            "[ ] First comment with hashtag cluster prepared\n"
            "[ ] Stories teaser scheduled 1 hour before main post\n"
            "[ ] Engagement response window: first 30 mins critical\n\n"
            + "-" * 54 + "\n"
            "STEP 8 — PERFORMANCE TRACKING\n"
            + "-" * 54 + "\n"
            "Track at 24h, 48h, 7 days:\n"
            "  - Reach, Impressions, Saves, Shares, Comments\n"
            "  - Follower growth delta\n"
            "  - Story swipe-ups if teaser used\n"
            f"Benchmark: competitor reference post achieved {likes:,} likes.\n"
            "Iterate on underperforming elements for next content cycle."
        )

        return brief
