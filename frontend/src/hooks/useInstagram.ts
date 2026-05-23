// React Query hooks for the connected-ecosystem Instagram pipeline.
//
// Pattern matches the existing useIntelligence.ts:
//   - Mutations for the scrape-and-persist endpoints (toast on success/failure)
//   - Queries for the read-only ones (cached, refetched manually)
//   - On successful scrape, invalidates the affected ecosystem tables
//     (viral-gallery, hooks, personas) so the existing pages refresh.

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { instagramApi } from "@/services/api/instagram";

// ── Niche → brands ─────────────────────────────────────────────────────────

export function useDiscoverBrands() {
  return useMutation({
    mutationFn: (data: { niche: string; limit?: number }) =>
      instagramApi.discoverBrands(data).then((r) => r.data),
    onSuccess: (data) => {
      const n = data.brands?.length ?? 0;
      toast.success(`Found ${n} top brand${n === 1 ? "" : "s"} for "${data.niche}"`);
    },
    onError: () => toast.error("Brand discovery failed"),
  });
}

// ── Profile scrape (PERSISTS into ecosystem) ───────────────────────────────

export function useScrapeProfile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      username: string;
      post_limit?: number;
      niche?: string;
      persist?: boolean;
    }) => instagramApi.scrapeProfile(data).then((r) => r.data),
    onSuccess: (data) => {
      const persisted = data.persistence?.persisted ?? 0;
      toast.success(
        `Scraped @${data.username} • ${data.posts?.length ?? 0} posts • ${persisted} saved`
      );
      // Refresh every ecosystem surface that may have received writes
      qc.invalidateQueries({ queryKey: ["viral-gallery"] });
      qc.invalidateQueries({ queryKey: ["hooks"] });
      qc.invalidateQueries({ queryKey: ["personas"] });
      qc.invalidateQueries({ queryKey: ["hook-distribution"] });
    },
    onError: () => toast.error("Profile scrape failed"),
  });
}

// ── Single post scrape (PERSISTS) ──────────────────────────────────────────

export function useScrapePost() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { url: string; niche?: string; persist?: boolean }) =>
      instagramApi.scrapePost(data).then((r) => r.data),
    onSuccess: () => {
      toast.success("Post scraped & saved");
      qc.invalidateQueries({ queryKey: ["viral-gallery"] });
      qc.invalidateQueries({ queryKey: ["hooks"] });
    },
    onError: () => toast.error("Post scrape failed"),
  });
}

// ── Full content-strategy analysis (PERSISTS) ──────────────────────────────

export function useAnalyzeProfile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      username: string;
      post_limit?: number;
      niche?: string;
      persist?: boolean;
    }) => instagramApi.analyzeProfile(data).then((r) => r.data),
    onSuccess: (data) => {
      const persisted = data.persistence?.persisted ?? 0;
      toast.success(`Analyzed @${data.username} • ${persisted} posts saved`);
      qc.invalidateQueries({ queryKey: ["viral-gallery"] });
      qc.invalidateQueries({ queryKey: ["hooks"] });
      qc.invalidateQueries({ queryKey: ["personas"] });
    },
    onError: () => toast.error("Profile analysis failed"),
  });
}

// ── Top viral posts only (PERSISTS top-N) ──────────────────────────────────

export function useTopViralPosts() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      username: string;
      post_limit?: number;
      top_n?: number;
      niche?: string;
      persist?: boolean;
    }) => instagramApi.topViralPosts(data).then((r) => r.data),
    onSuccess: (data) => {
      const persisted = data.persistence?.persisted ?? 0;
      const count = data.top_viral_posts?.length ?? 0;
      toast.success(`Top ${count} viral posts • ${persisted} saved`);
      qc.invalidateQueries({ queryKey: ["viral-gallery"] });
      qc.invalidateQueries({ queryKey: ["hooks"] });
    },
    onError: () => toast.error("Top viral fetch failed"),
  });
}

// ── Image visual analysis + prompt generation ──────────────────────────────

export function useVisualAnalysis() {
  return useMutation({
    mutationFn: (data: {
      image_url: string;
      niche?: string;
      post_data?: Record<string, unknown>;
    }) => instagramApi.visualAnalysis(data).then((r) => r.data),
    onError: () => toast.error("Visual analysis failed"),
  });
}

// ── Semantic / visual similarity search ────────────────────────────────────

export function useSimilarPosts() {
  return useMutation({
    mutationFn: (data: {
      query_text?: string;
      viral_post_id?: string;
      mode?: "caption" | "visual";
      limit?: number;
      threshold?: number;
    }) => instagramApi.similarPosts(data).then((r) => r.data),
    onError: () => toast.error("Similarity search failed"),
  });
}

// ── AI content generator ───────────────────────────────────────────────────

export function useGenerateContent() {
  return useMutation({
    mutationFn: (data: {
      niche: string;
      intent?: "post" | "reel" | "carousel" | "story";
      persona_id?: string;
      hook_type?: string;
      inspiration_top_n?: number;
    }) => instagramApi.generateContent(data).then((r) => r.data),
    onSuccess: (data) => {
      if (data.warning) toast.message(data.warning);
      else toast.success("Content brief generated");
    },
    onError: () => toast.error("Content generation failed"),
  });
}
