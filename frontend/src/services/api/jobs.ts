import { apiClient } from "./client";
import type {
  CreateJobRequest,
  Job,
  JobListResponse,
} from "@/types/job";

export const jobsApi = {
  list: async (): Promise<JobListResponse> => {
    const { data } = await apiClient.get<JobListResponse>("/api/jobs");
    return data;
  },

  get: async (id: string): Promise<Job> => {
    const { data } = await apiClient.get<Job>(`/api/jobs/${id}`);
    return data;
  },

  create: async (payload: CreateJobRequest): Promise<Job> => {
    const { data } = await apiClient.post<Job>("/api/jobs", payload);
    return data;
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/api/jobs/${id}`);
  },
};
