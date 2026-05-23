import { Trash2 } from "lucide-react";
import { JobProgressBar } from "@/components/jobs/JobProgressBar";
import { JobStatusBadge } from "@/components/jobs/JobStatusBadge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ACTIVE_JOB_STATUSES } from "@/lib/constants";
import { formatRelativeTime } from "@/lib/utils";
import type { Job } from "@/types/job";

interface JobPipelineCardProps {
  job: Job;
  onDelete: (id: string) => void;
  isDeleting?: boolean;
}

export function JobPipelineCard({ job, onDelete, isDeleting }: JobPipelineCardProps) {
  const active = ACTIVE_JOB_STATUSES.includes(job.status);

  const handleDelete = () => {
    if (confirm("Delete this job?")) onDelete(job.id);
  };

  return (
    <Card className="transition-all hover:border-border/80">
      <CardHeader className="flex flex-row items-start justify-between gap-4 space-y-0 pb-3">
        <div className="min-w-0 flex-1">
          <CardTitle className="flex flex-wrap items-center gap-2 text-sm">
            <span className="capitalize text-foreground">{job.category}</span>
            <span className="text-muted-foreground">·</span>
            <span className="font-mono text-[11px] text-muted-foreground">{job.id.slice(0, 8)}</span>
            <JobStatusBadge status={job.status} />
          </CardTitle>
          <p className="mt-1 text-[11px] text-muted-foreground">
            {job.hashtags.length} hashtags · created {formatRelativeTime(job.created_at)}
            {job.completed_at && ` · completed ${formatRelativeTime(job.completed_at)}`}
          </p>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7 shrink-0 text-muted-foreground hover:text-destructive"
          onClick={handleDelete}
          disabled={isDeleting}
        >
          <Trash2 className="h-3.5 w-3.5" />
        </Button>
      </CardHeader>

      <CardContent className="space-y-3 pt-0">
        {active ? (
          <JobProgressBar progress={job.progress} label="Pipeline running…" />
        ) : job.status === "failed" ? (
          <div className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {job.error_message ?? "Job failed"}
          </div>
        ) : (
          <div className="rounded-md bg-primary/5 px-3 py-2 text-xs text-primary">
            Pipeline complete — brands and posts are now in your intelligence database
          </div>
        )}

        <div className="flex flex-wrap gap-1">
          {job.hashtags.map((tag) => (
            <span
              key={tag}
              className="rounded-full bg-muted px-2 py-0.5 font-mono text-[10px] text-muted-foreground"
            >
              #{tag}
            </span>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
