import { ExternalLink, Zap } from "lucide-react";
import { cn, formatNumber } from "@/lib/utils";

export interface DiscoveredBrand {
  username: string;
  rank_score?: number;
  avg_engagement?: number;
  post_count?: number;
  is_egypt?: boolean;
  is_arabic?: boolean;
  total_likes?: number;
}

interface BrandDiscoveryCardProps {
  brand: DiscoveredBrand;
  rank: number;
  onScan?: (username: string) => void;
}

export function BrandDiscoveryCard({ brand, rank, onScan }: BrandDiscoveryCardProps) {
  const score = Math.round((brand.rank_score ?? 0) * 10) / 10;
  const scoreColor =
    score >= 80
      ? "text-primary"
      : score >= 50
      ? "text-gold"
      : "text-muted-foreground";

  return (
    <div className="intel-card group relative flex flex-col gap-3 rounded-lg border border-border bg-card p-4 transition-all hover:border-primary/30 hover:shadow-lg hover:shadow-primary/5">
      {/* Rank badge */}
      <div className="absolute -left-2 -top-2 flex h-5 w-5 items-center justify-center rounded-full bg-primary/20 text-[10px] font-bold text-primary">
        {rank}
      </div>

      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <span className="truncate font-mono text-sm font-semibold text-foreground">
              @{brand.username}
            </span>
            {brand.is_egypt && (
              <span className="shrink-0 rounded-full bg-primary/10 px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide text-primary">
                EG
              </span>
            )}
            {brand.is_arabic && (
              <span className="shrink-0 rounded-full bg-purple-intel/10 px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide text-purple-intel">
                AR
              </span>
            )}
          </div>
        </div>

        {/* Viral score */}
        <div className="flex shrink-0 flex-col items-end">
          <span className={cn("text-lg font-bold tabular-nums leading-none", scoreColor)}>
            {score.toFixed(0)}
          </span>
          <span className="text-[9px] uppercase tracking-wider text-muted-foreground">
            viral score
          </span>
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-3 gap-2 text-center">
        <div className="rounded-md bg-muted/50 py-1.5">
          <div className="text-xs font-semibold text-foreground">
            {formatNumber(brand.total_likes ?? 0)}
          </div>
          <div className="text-[9px] text-muted-foreground">Total Likes</div>
        </div>
        <div className="rounded-md bg-muted/50 py-1.5">
          <div className="text-xs font-semibold text-foreground">
            {brand.post_count ?? 0}
          </div>
          <div className="text-[9px] text-muted-foreground">Posts</div>
        </div>
        <div className="rounded-md bg-muted/50 py-1.5">
          <div className="text-xs font-semibold text-foreground">
            {((brand.avg_engagement ?? 0) * 100).toFixed(1)}%
          </div>
          <div className="text-[9px] text-muted-foreground">Avg ER</div>
        </div>
      </div>

      {/* Actions */}
      <div className="flex gap-2">
        <button
          onClick={() => onScan?.(brand.username)}
          className="flex flex-1 items-center justify-center gap-1.5 rounded-md bg-primary/10 px-3 py-1.5 text-xs font-medium text-primary transition-colors hover:bg-primary/20"
        >
          <Zap className="h-3 w-3" />
          Deep Scan
        </button>
        <a
          href={`https://instagram.com/${brand.username}`}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center justify-center rounded-md bg-muted/50 px-2.5 py-1.5 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
        >
          <ExternalLink className="h-3 w-3" />
        </a>
      </div>
    </div>
  );
}
