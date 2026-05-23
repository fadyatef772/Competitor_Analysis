import { apiClient } from "./client";

export const viralApi = {
  gallery: (params?: {
    sort_by?: string;
    hook_type?: string;
    username?: string;
    limit?: number;
    offset?: number;
  }) => apiClient.get("/api/viral/gallery", { params }),

  hookDistribution: () => apiClient.get("/api/viral/gallery/hook-distribution"),

  hooks: (params?: { hook_type?: string; niche?: string; limit?: number }) =>
    apiClient.get("/api/viral/hooks", { params }),

  hooksByType: (limit_per_type?: number) =>
    apiClient.get("/api/viral/hooks/by-type", { params: { limit_per_type } }),

  generateVariations: (hookId: string, count?: number) =>
    apiClient.post(`/api/viral/hooks/${hookId}/variations`, null, { params: { count } }),

  reverseEngineer: (postData: Record<string, unknown>) =>
    apiClient.post("/api/viral/reverse-engineer", postData),
};

export const trendsApi = {
  list: (params?: { unread_only?: boolean; limit?: number }) =>
    apiClient.get("/api/trends", { params }),

  markRead: (alertId: string) =>
    apiClient.patch(`/api/trends/${alertId}/read`),

  markAllRead: () => apiClient.post("/api/trends/mark-all-read"),
};

export const personasApi = {
  list: (limit?: number) =>
    apiClient.get("/api/personas", { params: { limit } }),

  extractForCompetitor: (username: string) =>
    apiClient.post(`/api/personas/competitor/${username}/extract`),

  forCompetitor: (username: string) =>
    apiClient.get(`/api/personas/competitor/${username}`),
};

export const collectionsApi = {
  list: () => apiClient.get("/api/collections"),

  get: (id: string) => apiClient.get(`/api/collections/${id}`),

  create: (data: { name: string; description?: string; color?: string }) =>
    apiClient.post("/api/collections", data),

  addItem: (
    collectionId: string,
    item: {
      item_type: string;
      viral_post_id?: string;
      hook_id?: string;
      item_preview?: Record<string, unknown>;
      tags?: string[];
      notes?: string;
    }
  ) => apiClient.post(`/api/collections/${collectionId}/items`, item),

  removeItem: (collectionId: string, itemId: string) =>
    apiClient.delete(`/api/collections/${collectionId}/items/${itemId}`),

  delete: (id: string) => apiClient.delete(`/api/collections/${id}`),
};

export const nicheApi = {
  list: (limit?: number) => apiClient.get("/api/niche", { params: { limit } }),

  get: (id: string) => apiClient.get(`/api/niche/${id}`),

  start: (data: { niche: string; input_type?: string; input_value?: string }) =>
    apiClient.post("/api/niche", data),
};

export const promptsApi = {
  generate: (data: {
    caption: string;
    hook_type: string;
    hook_text: string;
    emotional_triggers: string[];
    why_it_worked: string;
    username: string;
    niche?: string;
    viral_score?: number;
  }) => apiClient.post("/api/prompts/generate", data),
};
