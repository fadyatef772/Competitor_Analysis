import { useState } from "react";
import { Loader2, Radar, Search } from "lucide-react";
import { EmptyState } from "@/components/common/EmptyState";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useNicheScans, useStartNicheScan } from "@/hooks/useIntelligence";
import { formatNumber } from "@/lib/utils";

const NICHE_PRESETS = [
  "Hijab Fashion", "Streetwear", "Luxury Fashion", "Skincare",
  "Sportswear", "Restaurants", "Coffee Shops", "Perfumes",
];

type NicheScan = {
  id: string;
  niche: string;
  status: string;
  progress: number;
  brand_count: number;
  top_brands: {
    username: string;
    score: number;
    total_engagement: number;
    is_egypt: boolean;
  }[];
  trend_snapshot: {
    total_posts_analyzed: number;
  };
  created_at: string;
  completed_at: string;
  error_message: string;
};

export function NicheScannerPage() {
  const [niche, setNiche] = useState("");
  const { data, isLoading } = useNicheScans(20);
  const startScan = useStartNicheScan();

  const scans: NicheScan[] = data?.scans ?? [];

  const handleStart = (nicheValue: string) => {
    const value = nicheValue || niche;
    if (!value.trim()) return;
    startScan.mutate({ niche: value.trim() });
    setNiche("");
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Niche Scanner"
        description="Discover top Egyptian competitors in any fashion niche"
      />

      {/* Input */}
      <Card>
        <CardContent className="p-4 space-y-3">
          <div className="flex gap-2">
            <Input
              placeholder="Enter niche (e.g. 'Hijab Fashion', 'Sportswear')"
              value={niche}
              onChange={(e) => setNiche(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleStart("")}
              className="flex-1"
            />
            <Button
              onClick={() => handleStart("")}
              disabled={!niche.trim() || startScan.isPending}
              className="gap-1.5"
            >
              <Search className="h-4 w-4" />
              Scan
            </Button>
          </div>
          {/* Preset niches */}
          <div className="flex flex-wrap gap-1.5">
            {NICHE_PRESETS.map((preset) => (
              <button
                key={preset}
                onClick={() => handleStart(preset)}
                disabled={startScan.isPending}
                className="rounded-full border border-border px-3 py-1 text-xs text-muted-foreground transition-colors hover:border-primary/40 hover:text-primary"
              >
                {preset}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Scan results */}
      {isLoading ? (
        <LoadingSpinner label="Loading scans…" />
      ) : scans.length === 0 ? (
        <EmptyState
          title="No niche scans yet"
          description="Enter a niche above to discover top Egyptian competitors."
          icon={<Radar className="h-10 w-10 text-muted-foreground/30" />}
        />
      ) : (
        <div className="space-y-4">
          {scans.map((scan) => (
            <NicheScanCard key={scan.id} scan={scan} />
          ))}
        </div>
      )}
    </div>
  );
}

function NicheScanCard({ scan }: { scan: NicheScan }) {
  const [expanded, setExpanded] = useState(scan.status === "completed");
  const isActive = ["pending", "scanning", "analyzing"].includes(scan.status);

  return (
    <Card className={isActive ? "border-primary/30" : ""}>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2 text-base font-bold">
            {scan.niche}
            <StatusBadge status={scan.status} />
          </CardTitle>
          <span className="text-[11px] text-muted-foreground">
            {new Date(scan.created_at).toLocaleDateString()}
          </span>
        </div>
      </CardHeader>
      <CardContent>
        {/* In-progress bar */}
        {isActive && (
          <div className="mb-3">
            <div className="mb-1 flex items-center gap-2">
              <Loader2 className="h-3.5 w-3.5 animate-spin text-primary" />
              <span className="text-xs text-primary capitalize">{scan.status}…</span>
              <span className="ml-auto text-xs text-muted-foreground">{scan.progress}%</span>
            </div>
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
              <div
                className="h-full rounded-full bg-primary transition-all"
                style={{ width: `${scan.progress}%` }}
              />
            </div>
          </div>
        )}

        {/* Error */}
        {scan.status === "failed" && (
          <p className="text-xs text-destructive">{scan.error_message ?? "Scan failed"}</p>
        )}

        {/* Results */}
        {scan.status === "completed" && (
          <>
            <div className="mb-3 flex items-center gap-4 text-xs text-muted-foreground">
              <span>{scan.brand_count} brands found</span>
              {scan.trend_snapshot?.total_posts_analyzed > 0 && (
                <span>{formatNumber(scan.trend_snapshot.total_posts_analyzed)} posts analyzed</span>
              )}
            </div>

            {scan.top_brands?.length > 0 && (
              <>
                <button
                  onClick={() => setExpanded(!expanded)}
                  className="mb-2 text-[11px] text-primary hover:underline"
                >
                  {expanded ? "Hide brands ↑" : `Show top ${Math.min(scan.top_brands.length, 5)} brands ↓`}
                </button>
                {expanded && (
                  <div className="space-y-1.5">
                    {scan.top_brands.slice(0, 5).map((brand, i) => (
                      <div
                        key={brand.username}
                        className="flex items-center gap-3 rounded-md bg-accent/50 px-3 py-2"
                      >
                        <span className="text-[11px] text-muted-foreground w-4">#{i + 1}</span>
                        <span className="flex-1 text-xs font-medium">@{brand.username}</span>
                        {brand.is_egypt && (
                          <span className="rounded-full bg-primary/10 px-1.5 py-0.5 text-[10px] text-primary">
                            EG
                          </span>
                        )}
                        <span className="text-xs text-muted-foreground">
                          {brand.score?.toFixed(1)} score
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { cls: string; label: string }> = {
    pending:   { cls: "bg-muted text-muted-foreground", label: "Pending" },
    scanning:  { cls: "bg-primary/10 text-primary border border-primary/30", label: "Scanning" },
    analyzing: { cls: "bg-blue-intel/10 text-blue-intel border border-blue-intel/30", label: "Analyzing" },
    completed: { cls: "bg-primary/10 text-primary border border-primary/30", label: "Done" },
    failed:    { cls: "bg-destructive/10 text-destructive border border-destructive/30", label: "Failed" },
  };
  const s = map[status] ?? map.pending;
  return (
    <span className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${s.cls}`}>
      {s.label}
    </span>
  );
}
