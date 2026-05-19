import { Badge } from "@/components/ui/badge";
import { JOB_STATUS_LABELS } from "@/lib/constants";
import type { JobStatus } from "@/types/job";

const variantByStatus: Record<JobStatus, "default" | "success" | "destructive" | "warning" | "secondary"> = {
  pending: "secondary",
  scraping_hashtags: "warning",
  ranking: "warning",
  filtering: "warning",
  deep_scraping: "warning",
  analyzing: "warning",
  completed: "success",
  failed: "destructive",
  cancelled: "destructive",
};

export function JobStatusBadge({ status }: { status: JobStatus }) {
  return (
    <Badge variant={variantByStatus[status]}>
      {JOB_STATUS_LABELS[status] ?? status}
    </Badge>
  );
}
