import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { competitorApi } from "@/services/api/competitor";

const LIST_KEY = ["competitor"] as const;
const detailKey = (username: string) => ["competitor", username] as const;

const ACTIVE_STATUSES = ["pending", "scraping", "analyzing"];

export function useCompetitorList() {
  return useQuery({
    queryKey: LIST_KEY,
    queryFn: competitorApi.list,
  });
}

export function useCompetitorAnalysis(username: string) {
  return useQuery({
    queryKey: detailKey(username),
    queryFn: () => competitorApi.get(username),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status && ACTIVE_STATUSES.includes(status) ? 3000 : false;
    },
    enabled: !!username,
  });
}

export function useAnalyzeCompetitor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (username: string) => competitorApi.analyze(username),
    onSuccess: (data) => {
      toast.success(`Analysis started for @${data.username}`);
      void qc.invalidateQueries({ queryKey: LIST_KEY });
      void qc.setQueryData(detailKey(data.username), data);
    },
    onError: () => {
      toast.error("Failed to start analysis. Please try again.");
    },
  });
}

export function useDeleteCompetitor() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (username: string) => competitorApi.delete(username),
    onSuccess: (_data, username) => {
      toast.success(`Deleted analysis for @${username}`);
      void qc.invalidateQueries({ queryKey: LIST_KEY });
      void qc.removeQueries({ queryKey: detailKey(username) });
    },
  });
}
