import { cn } from "@/lib/utils";

const HOOK_COLORS: Record<string, { bg: string; text: string; border: string; label: string }> = {
  curiosity:      { bg: "bg-blue-intel/10",   text: "text-blue-intel",   border: "border-blue-intel", label: "Curiosity" },
  emotional:      { bg: "bg-purple-intel/10", text: "text-purple-intel", border: "border-purple-intel", label: "Emotional" },
  social_proof:   { bg: "bg-gold/10",         text: "text-gold",         border: "border-gold", label: "Social Proof" },
  storytelling:   { bg: "bg-teal-intel/10",   text: "text-teal-intel",   border: "border-teal-intel", label: "Storytelling" },
  urgency:        { bg: "bg-red-900/20",       text: "text-red-400",      border: "border-red-800", label: "Urgency" },
  exclusivity:    { bg: "bg-gold/10",         text: "text-gold",         border: "border-gold", label: "Exclusivity" },
  transformation: { bg: "bg-primary/10",      text: "text-primary",      border: "border-primary/30", label: "Transformation" },
  question:       { bg: "bg-blue-intel/10",   text: "text-blue-intel",   border: "border-blue-intel", label: "Question" },
  controversy:    { bg: "bg-red-900/20",       text: "text-red-400",      border: "border-red-800", label: "Controversy" },
  direct:         { bg: "bg-accent",          text: "text-muted-foreground", border: "border-border", label: "Direct" },
};

interface HookTypeBadgeProps {
  hookType: string;
  className?: string;
}

export function HookTypeBadge({ hookType, className }: HookTypeBadgeProps) {
  const colors = HOOK_COLORS[hookType] ?? HOOK_COLORS.direct;
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium",
        colors.bg,
        colors.text,
        colors.border,
        className
      )}
    >
      {colors.label}
    </span>
  );
}
