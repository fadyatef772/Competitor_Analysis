import { useQuery } from "@tanstack/react-query";

import { brandsApi } from "@/services/api/brands";
import type { Category } from "@/lib/constants";

export function useTopBrands(category: Category, jobId?: string) {
  return useQuery({
    queryKey: ["brands", "top", category, jobId],
    queryFn: () => brandsApi.top({ category, job_id: jobId }),
  });
}

export function useMarketOverview(category: Category, jobId?: string) {
  return useQuery({
    queryKey: ["brands", "overview", category, jobId],
    queryFn: () => brandsApi.marketOverview({ category, job_id: jobId }),
  });
}

export function useBrand(username: string | undefined, jobId?: string) {
  return useQuery({
    queryKey: ["brands", "detail", username, jobId],
    queryFn: () => brandsApi.detail(username!, jobId),
    enabled: Boolean(username),
  });
}

export function useBrandPosts(username: string | undefined) {
  return useQuery({
    queryKey: ["brands", "posts", username],
    queryFn: () => brandsApi.posts(username!),
    enabled: Boolean(username),
  });
}
