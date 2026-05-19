import { Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";

interface SpinnerProps {
  className?: string;
  label?: string;
}

export function LoadingSpinner({ className, label }: SpinnerProps) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-8">
      <Loader2 className={cn("h-6 w-6 animate-spin text-muted-foreground", className)} />
      {label && <p className="text-sm text-muted-foreground">{label}</p>}
    </div>
  );
}
