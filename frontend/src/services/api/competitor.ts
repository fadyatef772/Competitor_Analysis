import type { CompetitorAnalysis, CompetitorListResponse } from "@/types/competitor";
import { apiClient } from "./client";

export const competitorApi = {
  analyze: async (username: string): Promise<CompetitorAnalysis> => {
    const { data } = await apiClient.post<CompetitorAnalysis>("/api/competitor", { username });
    return data;
  },

  list: async (): Promise<CompetitorListResponse> => {
    const { data } = await apiClient.get<CompetitorListResponse>("/api/competitor");
    return data;
  },

  get: async (username: string): Promise<CompetitorAnalysis> => {
    const { data } = await apiClient.get<CompetitorAnalysis>(`/api/competitor/${username}`);
    return data;
  },

  delete: async (username: string): Promise<void> => {
    await apiClient.delete(`/api/competitor/${username}`);
  },
};
