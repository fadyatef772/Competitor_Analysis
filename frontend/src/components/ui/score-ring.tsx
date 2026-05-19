import { cn } from "@/lib/utils";

interface ScoreRingProps {
  score: number;
  size?: number;
  strokeWidth?: number;
  label?: string;
  sublabel?: string;
  color?: "green" | "gold" | "blue" | "purple" | "teal";
  className?: string;
}

const COLOR_MAP = {
  green:  { stroke: "hsl(142 70% 45%)", glow: "hsl(142 70% 45% / 0.3)", text: "text-primary" },
  gold:   { stroke: "hsl(43 96% 56%)", glow: "hsl(43 96% 56% / 0.3)",  text: "text-gold" },
  blue:   { stroke: "hsl(210 100% 60%)", glow: "hsl(210 100% 60% / 0.3)", text: "text-blue-intel" },
  purple: { stroke: "hsl(270 75% 65%)", glow: "hsl(270 75% 65% / 0.3)", text: "text-purple-intel" },
  teal:   { stroke: "hsl(175 65% 47%)", glow: "hsl(175 65% 47% / 0.3)",  text: "text-teal-intel" },
};

export function ScoreRing({
  score,
  size = 72,
  strokeWidth = 5,
  label,
  sublabel,
  color = "green",
  className,
}: ScoreRingProps) {
  const radius = (size - strokeWidth * 2) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (Math.min(score, 100) / 100) * circumference;
  const colors = COLOR_MAP[color];

  return (
    <div className={cn("flex flex-col items-center gap-1", className)}>
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          {/* Track */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="hsl(220 18% 14%)"
            strokeWidth={strokeWidth}
          />
          {/* Progress */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={colors.stroke}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            style={{
              transition: "stroke-dashoffset 0.6s ease",
              filter: `drop-shadow(0 0 4px ${colors.glow})`,
            }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className={cn("text-sm font-bold tabular-nums", colors.text)}>
            {Math.round(score)}
          </span>
        </div>
      </div>
      {label && (
        <span className="text-[11px] font-medium text-foreground">{label}</span>
      )}
      {sublabel && (
        <span className="text-[10px] text-muted-foreground">{sublabel}</span>
      )}
    </div>
  );
}
