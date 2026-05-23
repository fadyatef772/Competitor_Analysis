// TypeScript types for the /api/instagram/* endpoints.
//
// These mirror the Pydantic response shapes in backend/app/routers/instagram.py.
// Treat them as the contract — if the backend changes a field, update here.

// ── Persistence summary returned by every PERSISTS endpoint ────────────────

export type PersistenceSummary = {
  persisted:        number;
  hook_writes?:     number;
  persona_matches?: number;
  viral_post_id?:   string | null;
  hook_id?:         string | null;
  errors?:          string[];
  error?:           string;
};

// ── Brand discovery ────────────────────────────────────────────────────────

export type DiscoveredBrand = {
  username:         string;
  total_engagement: number;
  post_count:       number;
  hashtag_sources:  string[];
  avg_likes:        number;
  followers:        number;
  rank_score:       number;
  source?:          "playwright" | "instaloader" | "mock";
};

export type DiscoverBrandsResponse = {
  niche:  string;
  brands: DiscoveredBrand[];
  total:  number;
  source: "playwright" | "instaloader" | "mock" | "none";
};

// ── Profile + posts ────────────────────────────────────────────────────────

export type ScrapedComment = {
  username: string;
  text:     string;
  likes?:   number;
};

export type ScrapedPost = {
  post_id:         string;
  shortcode:       string;
  url:             string;
  caption:         string;
  image_url:       string | null;
  thumbnail_url:   string | null;
  video_url:       string | null;
  is_video:        boolean;
  content_type:    "image" | "video" | "carousel";
  likes:           number;
  comments_count:  number;
  views:           number;
  posted_at:       string | null;
  username:        string;
  location:        string | null;
  comments?:       ScrapedComment[];
  viral_score?:    number;
  engagement_rate?: number;
  hook_type?:      string;
  hook?:           string;
  cta?:            string | null;
  hashtags?:       string[];
  content_dna?:    Record<string, unknown>;
};

export type ScrapedProfile = {
  success:         boolean;
  username:        string;
  full_name:       string;
  biography:       string;
  followers:       number;
  following:       number;
  post_count:      number;
  profile_pic_url: string | null;
  is_private:      boolean;
  is_business:     boolean;
  is_verified:     boolean;
  external_url:    string | null;
  posts:           ScrapedPost[];
  sample_captions: string[];
  scraped_at:      string;
  source?:         "playwright" | "instaloader" | "mock";
  persistence?:    PersistenceSummary;
};

// ── Content strategy analysis ──────────────────────────────────────────────

export type ContentStrategyAnalysis = {
  total_posts:        number;
  followers:          number;
  avg_viral_score:    number;
  hook_distribution:  Record<string, number>;
  tone_breakdown:     Record<string, number>;
  cta_patterns:       Record<string, number>;
  top_triggers:       string[];
  strategy_blueprint: string;
  posting_cadence?:   {
    avg_likes:    number;
    avg_comments: number;
    posts_count:  number;
  };
};

export type AnalyzeProfileResponse = {
  username: string;
  profile: {
    full_name:   string;
    biography:   string;
    followers:   number;
    following:   number;
    post_count:  number;
    is_verified: boolean;
    is_business: boolean;
  };
  content_strategy: ContentStrategyAnalysis;
  posts_analyzed:   number;
  persistence:      PersistenceSummary;
};

// ── Top viral posts ────────────────────────────────────────────────────────

export type TopViralPostsResponse = {
  username:        string;
  followers:       number;
  top_viral_posts: ScrapedPost[];
  total_analyzed:  number;
  persistence:     PersistenceSummary;
};

// ── Visual analysis ────────────────────────────────────────────────────────

export type DominantColor = {
  hex:        string;
  name:       string;
  percentage: number;
};

export type VisualAnalysisData = {
  success:                  boolean;
  url:                      string;
  // Heuristic (Pillow + cv2) fields
  dominant_colors:          DominantColor[];
  color_palette_name:       string;
  brightness:               number;
  contrast_ratio:           number;
  saturation_level:         string;
  is_dark_theme:            boolean;
  is_high_contrast:         boolean;
  aesthetic_category:       string;
  visual_style:             string;
  composition_style:        string;
  lighting_style:           string;
  color_mood:               string;
  editing_style:            string;
  design_complexity:        string;
  edge_density?:            number;
  composition_thirds_score?: number;
  blur_score?:              number;
  // Gemini-merged fields (when vision_source === "gemini")
  brand_archetype?:         string;
  target_emotion?:          string;
  psychological_triggers?:  string[];
  subjects?:                string[];
  key_visual_elements?:     string[];
  recreation_directives?:   string;
  fingerprint_text?:        string;
  vision_source:            "gemini" | "heuristic_only";
  vision_error?:            string;
};

export type VisualAnalysisResponse = {
  image_url: string;
  niche:     string;
  analysis:  VisualAnalysisData;
  prompts: {
    image_prompt:     string;
    caption_prompt:   string;
    recreation_brief: string;
  };
};

// ── Similar posts ──────────────────────────────────────────────────────────

export type SimilarPostMatch = {
  id:                  string;
  post_id:             string;
  username:            string;
  caption?:            string;
  image_url:           string | null;
  viral_score:         number;
  hook_type?:          string;
  visual_style?:       string;
  aesthetic_category?: string;
  similarity:          number;          // 0..1
};

export type SimilarPostsResponse = {
  mode:      "caption" | "visual";
  query:     string;
  rpc:       string;
  matches:   SimilarPostMatch[];
  total:     number;
  threshold: number;
};

// ── Content generator ──────────────────────────────────────────────────────

export type GenerateContentResponse = {
  niche:              string;
  intent:             string;
  hook_type:          string | null;
  persona_id:         string | null;
  inspiration_count:  number;
  inspiration_ids:    string[];
  generated_brief:    string;
  provider:           string | null;
  warning?:           string;
};
