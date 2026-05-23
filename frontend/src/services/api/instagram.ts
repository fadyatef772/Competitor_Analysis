// Frontend client for the connected-ecosystem /api/instagram/* endpoints.
//
// Every persisting endpoint defaults to ``persist=true`` so the call
// transparently writes into viral_posts + hook_library + viral_post_personas
// via the backend EcosystemWriter.  Pass ``persist: false`` to bypass that
// when you only want a preview (e.g. interactive exploration in the UI).

import { apiClient } from "./client";
import type {
  AnalyzeProfileResponse,
  DiscoverBrandsResponse,
  GenerateContentResponse,
  ScrapedPost,
  ScrapedProfile,
  SimilarPostsResponse,
  TopViralPostsResponse,
  VisualAnalysisResponse,
} from "@/types/instagram";

// ── Niche → brand discovery ────────────────────────────────────────────────

export const instagramApi = {
  discoverBrands: (data: { niche: string; limit?: number }) =>
    apiClient.post<DiscoverBrandsResponse>("/api/instagram/discover-brands", data),

  // ── Profile / post scraping (persists by default) ────────────────────────

  scrapeProfile: (data: {
    username:   string;
    post_limit?: number;
    niche?:     string;
    persist?:   boolean;
  }) => apiClient.post<ScrapedProfile>("/api/instagram/scrape-profile", data),

  scrapePost: (data: {
    url:      string;
    niche?:   string;
    persist?: boolean;
  }) => apiClient.post<ScrapedPost & { persistence?: unknown }>(
    "/api/instagram/scrape-post",
    data
  ),

  analyzeProfile: (data: {
    username:   string;
    post_limit?: number;
    niche?:     string;
    persist?:   boolean;
  }) => apiClient.post<AnalyzeProfileResponse>("/api/instagram/analyze-profile", data),

  topViralPosts: (data: {
    username:   string;
    post_limit?: number;
    top_n?:     number;
    niche?:     string;
    persist?:   boolean;
  }) => apiClient.post<TopViralPostsResponse>("/api/instagram/top-viral-posts", data),

  // ── Image-level visual + prompt generation ───────────────────────────────

  visualAnalysis: (data: {
    image_url: string;
    niche?:    string;
    post_data?: Record<string, unknown>;
  }) => apiClient.post<VisualAnalysisResponse>("/api/instagram/visual-analysis", data),

  // ── Similarity search ────────────────────────────────────────────────────

  similarPosts: (data: {
    query_text?:    string;
    viral_post_id?: string;
    mode?:          "caption" | "visual";
    limit?:         number;
    threshold?:     number;
  }) => apiClient.post<SimilarPostsResponse>("/api/instagram/similar-posts", data),

  // ── AI content generator ────────────────────────────────────────────────

  generateContent: (data: {
    niche:               string;
    intent?:             "post" | "reel" | "carousel" | "story";
    persona_id?:         string;
    hook_type?:          string;
    inspiration_top_n?:  number;
  }) => apiClient.post<GenerateContentResponse>("/api/instagram/generate-content", data),
};
