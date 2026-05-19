import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { jobsApi } from "@/services/api/jobs";
import { ACTIVE_JOB_STATUSES } from "@/lib/constants";
import type { CreateJobRequest, Job } from "@/types/job";

const JOBS_KEY = ["jobs"] as const;

export function useJobs() {
  return useQuery({
    queryKey: JOBS_KEY,
    queryFn: jobsApi.list,
  });
}

export function useJob(id: string | undefined, options?: { enabled?: boolean }) {
  return useQuery<Job>({
    queryKey: ["jobs", id],
    queryFn: () => jobsApi.get(id!),
    enabled: Boolean(id) && (options?.enabled ?? true),
    // Poll while active
    refetchInterval: (query) => {
      const job = query.state.data;
      if (job && ACTIVE_JOB_STATUSES.includes(job.status)) return 3_000;
      return false;
    },
  });
}

export function useCreateJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateJobRequest) => jobsApi.create(payload),
    onSuccess: (job) => {
      toast.success(`Scrape job started for ${job.category}`);
      void qc.invalidateQueries({ queryKey: JOBS_KEY });
    },
  });
}

export function useDeleteJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => jobsApi.delete(id),
    onSuccess: () => {
      toast.success("Job deleted");
      void qc.invalidateQueries({ queryKey: JOBS_KEY });
    },
  });
}
