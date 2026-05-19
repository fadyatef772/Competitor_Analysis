import type { Category } from "@/lib/constants";

export type JobStatus =
  | "pending"
  | "scraping_hashtags"
  | "ranking"
  | "filtering"
  | "deep_scraping"
  | "analyzing"
  | "completed"
  | "failed"
  | "cancelled";

export interface Job {
  id: string;
  user_id: string;
  category: Category;
  hashtags: string[];
  status: JobStatus;
  progress: number;
  error_message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface JobListResponse {
  jobs: Job[];
  total: number;
}

export interface CreateJobRequest {
  category: Category;
  hashtags?: string[];
}
