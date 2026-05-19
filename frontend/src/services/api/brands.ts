import { apiClient } from "./client";
import type {
  Brand,
  MarketOverview,
  Post,
  TopBrandsResponse,
} from "@/types/brand";

export const brandsApi = {
  top: async (params: {
    category: "men" | "women";
    job_id?: string;
    limit?: number;
  }): Promise<TopBrandsResponse> => {
    const { data } = await apiClient.get<TopBrandsResponse>("/api/brands/top", {
      params,
    });
    return data;
  },

  marketOverview: async (params: {
    category: "men" | "women";
    job_id?: string;
  }): Promise<MarketOverview> => {
    const { data } = await apiClient.get<MarketOverview>(
      "/api/brands/market-overview",
      { params }
    );
    return data;
  },

  detail: async (username: string, job_id?: string): Promise<Brand> => {
    const { data } = await apiClient.get<Brand>(`/api/brands/${username}`, {
      params: job_id ? { job_id } : undefined,
    });
    return data;
  },

  posts: async (
    username: string,
    limit = 20
  ): Promise<{ username: string; posts: Post[] }> => {
    const { data } = await apiClient.get(`/api/brands/${username}/posts`, {
      params: { limit },
    });
    return data;
  },
};
