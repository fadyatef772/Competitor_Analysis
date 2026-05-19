import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";

import { EmptyState } from "@/components/common/EmptyState";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { JobProgressBar } from "@/components/jobs/JobProgressBar";
import { JobStatusBadge } from "@/components/jobs/JobStatusBadge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useCreateJob, useDeleteJob, useJobs } from "@/hooks/useJobs";
import { ACTIVE_JOB_STATUSES, type Category } from "@/lib/constants";
import { formatRelativeTime } from "@/lib/utils";

export function JobsPage() {
  const { data, isLoading } = useJobs();
  const createJob = useCreateJob();
  const deleteJob = useDeleteJob();

  const [category, setCategory] = useState<Category>("women");
  const jobs = data?.jobs ?? [];

  const handleCreate = async () => {
    await createJob.mutateAsync({ category });
  };

  return (
    <div>
      <PageHeader
        title="Scrape Jobs"
        description="Submit and monitor Instagram scraping jobs"
        actions={
          <div className="flex gap-2">
            <Select
              value={category}
              onValueChange={(v) => setCategory(v as Category)}
            >
              <SelectTrigger className="w-32">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="women">Women</SelectItem>
                <SelectItem value="men">Men</SelectItem>
              </SelectContent>
            </Select>
            <Button onClick={handleCreate} disabled={createJob.isPending}>
              <Plus className="h-4 w-4" />
              {createJob.isPending ? "Starting…" : "New scrape"}
            </Button>
          </div>
        }
      />

      {isLoading ? (
        <LoadingSpinner />
      ) : jobs.length === 0 ? (
        <EmptyState
          title="No jobs yet"
          description="Start your first scrape to discover top Egyptian fashion brands."
        />
      ) : (
        <div className="space-y-4">
          {jobs.map((job) => {
            const active = ACTIVE_JOB_STATUSES.includes(job.status);
            return (
              <Card key={job.id}>
                <CardHeader className="flex flex-row items-start justify-between gap-4 space-y-0 pb-3">
                  <div>
                    <CardTitle className="flex items-center gap-3 text-base">
                      <span className="capitalize">{job.category}</span>
                      <JobStatusBadge status={job.status} />
                    </CardTitle>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {job.hashtags.length} hashtags · created{" "}
                      {formatRelativeTime(job.created_at)}
                    </p>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => {
                      if (confirm("Delete this job?")) {
                        deleteJob.mutate(job.id);
                      }
                    }}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </CardHeader>
                <CardContent>
                  {active ? (
                    <JobProgressBar
                      progress={job.progress}
                      label="In progress…"
                    />
                  ) : job.status === "failed" ? (
                    <p className="text-sm text-destructive">
                      {job.error_message ?? "Job failed"}
                    </p>
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      Completed{" "}
                      {job.completed_at
                        ? formatRelativeTime(job.completed_at)
                        : ""}
                    </p>
                  )}
                  <div className="mt-3 flex flex-wrap gap-1">
                    {job.hashtags.map((tag) => (
                      <span
                        key={tag}
                        className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground"
                      >
                        #{tag}
                      </span>
                    ))}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
