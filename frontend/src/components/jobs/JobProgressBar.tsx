import { Progress } from "@/components/ui/progress";

interface Props {
  progress: number;
  label?: string;
}

export function JobProgressBar({ progress, label }: Props) {
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span>{label}</span>
        <span>{progress}%</span>
      </div>
      <Progress value={progress} />
    </div>
  );
}
