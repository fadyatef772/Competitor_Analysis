import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  collectionsApi,
  nicheApi,
  personasApi,
  promptsApi,
  trendsApi,
  viralApi,
} from "@/services/api/intelligence";

// ── Viral Gallery ──────────────────────────────────────────────────────────

export function useViralGallery(params?: {
  sort_by?: string;
  hook_type?: string;
  username?: string;
  limit?: number;
  offset?: number;
}) {
  return useQuery({
    queryKey: ["viral-gallery", params],
    queryFn: () => viralApi.gallery(params).then((r) => r.data),
    staleTime: 60_000,
  });
}

export function useHookDistribution() {
  return useQuery({
    queryKey: ["hook-distribution"],
    queryFn: () => viralApi.hookDistribution().then((r) => r.data),
    staleTime: 120_000,
  });
}

export function useHooks(params?: { hook_type?: string; niche?: string }) {
  return useQuery({
    queryKey: ["hooks", params],
    queryFn: () => viralApi.hooks(params).then((r) => r.data),
    staleTime: 60_000,
  });
}

export function useHooksByType(limit_per_type?: number) {
  return useQuery({
    queryKey: ["hooks-by-type", limit_per_type],
    queryFn: () => viralApi.hooksByType(limit_per_type).then((r) => r.data),
    staleTime: 60_000,
  });
}

export function useGenerateVariations() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ hookId, count }: { hookId: string; count?: number }) =>
      viralApi.generateVariations(hookId, count).then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["hooks"] });
      toast.success("Hook variations generated");
    },
    onError: () => toast.error("Failed to generate variations"),
  });
}

// ── Trends ────────────────────────────────────────────────────────────────

export function useTrends(params?: { unread_only?: boolean; limit?: number }) {
  return useQuery({
    queryKey: ["trends", params],
    queryFn: () => trendsApi.list(params).then((r) => r.data),
    staleTime: 30_000,
    refetchInterval: 60_000,
  });
}

export function useMarkTrendRead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (alertId: string) => trendsApi.markRead(alertId).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["trends"] }),
  });
}

export function useMarkAllTrendsRead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => trendsApi.markAllRead().then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["trends"] }),
  });
}

// ── Personas ──────────────────────────────────────────────────────────────

export function usePersonas(limit?: number) {
  return useQuery({
    queryKey: ["personas", limit],
    queryFn: () => personasApi.list(limit).then((r) => r.data),
    staleTime: 120_000,
  });
}

export function useExtractPersona() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (username: string) =>
      personasApi.extractForCompetitor(username).then((r) => r.data),
    onSuccess: (_, username) => {
      toast.success(`Extracting persona for @${username}…`);
      qc.invalidateQueries({ queryKey: ["personas"] });
    },
    onError: () => toast.error("Failed to start persona extraction"),
  });
}

export function useCompetitorPersonas(username: string) {
  return useQuery({
    queryKey: ["personas-competitor", username],
    queryFn: () => personasApi.forCompetitor(username).then((r) => r.data),
    enabled: !!username,
  });
}

// ── Collections ───────────────────────────────────────────────────────────

export function useCollections() {
  return useQuery({
    queryKey: ["collections"],
    queryFn: () => collectionsApi.list().then((r) => r.data),
    staleTime: 60_000,
  });
}

export function useCollection(id: string) {
  return useQuery({
    queryKey: ["collection", id],
    queryFn: () => collectionsApi.get(id).then((r) => r.data),
    enabled: !!id,
  });
}

export function useCreateCollection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { name: string; description?: string; color?: string }) =>
      collectionsApi.create(data).then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["collections"] });
      toast.success("Collection created");
    },
    onError: () => toast.error("Failed to create collection"),
  });
}

export function useDeleteCollection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => collectionsApi.delete(id).then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["collections"] });
      toast.success("Collection deleted");
    },
  });
}

export function useAddToCollection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      collectionId,
      item,
    }: {
      collectionId: string;
      item: {
        item_type: string;
        viral_post_id?: string;
        hook_id?: string;
        item_preview?: Record<string, unknown>;
      };
    }) => collectionsApi.addItem(collectionId, item).then((r) => r.data),
    onSuccess: (_, { collectionId }) => {
      qc.invalidateQueries({ queryKey: ["collection", collectionId] });
      qc.invalidateQueries({ queryKey: ["collections"] });
      toast.success("Saved to collection");
    },
    onError: () => toast.error("Already in collection or save failed"),
  });
}

// ── Niche Scanner ─────────────────────────────────────────────────────────

const ACTIVE_SCAN_STATUSES = new Set(["pending", "scanning", "analyzing"]);

export function useNicheScans(limit?: number) {
  return useQuery({
    queryKey: ["niche-scans", limit],
    queryFn: () => nicheApi.list(limit).then((r) => r.data),
    staleTime: 5_000,
    refetchInterval: (query) => {
      const scans: { status: string }[] = query.state.data?.scans ?? [];
      return scans.some((s) => ACTIVE_SCAN_STATUSES.has(s.status)) ? 2_000 : 30_000;
    },
  });
}

export function useNicheScan(id: string) {
  return useQuery({
    queryKey: ["niche-scan", id],
    queryFn: () => nicheApi.get(id).then((r) => r.data),
    enabled: !!id,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "completed" || status === "failed" ? false : 3000;
    },
  });
}

export function useStartNicheScan() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { niche: string; input_type?: string; input_value?: string }) =>
      nicheApi.start(data).then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["niche-scans"] });
      toast.success("Niche scan started");
    },
    onError: () => toast.error("Failed to start scan"),
  });
}

// ── Prompt Lab ────────────────────────────────────────────────────────────

export function useGeneratePrompts() {
  return useMutation({
    mutationFn: (data: {
      caption: string;
      hook_type: string;
      hook_text: string;
      emotional_triggers: string[];
      why_it_worked: string;
      username: string;
      niche?: string;
      viral_score?: number;
    }) => promptsApi.generate(data).then((r) => r.data),
    onError: () => toast.error("Failed to generate prompts"),
  });
}
