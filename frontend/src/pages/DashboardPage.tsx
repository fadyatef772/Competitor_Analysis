import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Flame,
  TrendingUp,
  Users,
  Zap,
} from "lucide-react";

import { BrandTable } from "@/components/brands/BrandTable";
import { EmptyState } from "@/components/common/EmptyState";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useMarketOverview, useTopBrands } from "@/hooks/useBrands";
import { useTrends } from "@/hooks/useIntelligence";
import type { Category } from "@/lib/constants";
import { formatNumber, formatPercent } from "@/lib/utils";

export function DashboardPage() {
  const [category, setCategory] = useState<Category>("women");
  const { data: topData, isLoading: brandsLoading } = useTopBrands(category);
  const { data: overview } = useMarketOverview(category);
  const { data: trendsData } = useTrends({ limit: 3 });

  const brands = topData?.brands ?? [];
  const trends = trendsData?.alerts ?? [];
  const unreadTrends = trendsData?.unread_count ?? 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Intelligence Dashboard"
        description="Egyptian fashion market — viral intelligence command center"
        actions={
          <Select value={category} onValueChange={(v: string) => setCategory(v as Category)}>
            <SelectTrigger className="w-36">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="women">Women</SelectItem>
              <SelectItem value="men">Men</SelectItem>
            </SelectContent>

          </Select>
        }
      />

      {/* ── KPI Row ──────────────────────────────────────────────────────── */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <IntelKpi
          icon={<Users className="h-4 w-4 text-blue-400" />}
          label="Brands Analyzed"
          value={overview?.brands_analyzed ?? 0}
          accent="blue"
        />
        <IntelKpi
          icon={<TrendingUp className="h-4 w-4 text-primary" />}
          label="Top Brand"
          value={overview?.top_brand ? `@${overview.top_brand}` : "—"}
          accent="green"
        />
        <IntelKpi
          icon={<Flame className="h-4 w-4 text-gold" />}
          label="Avg Engagement"
          value={formatPercent(overview?.avg_engagement_rate)}
          accent="gold"
        />
        <IntelKpi
          icon={<Activity className="h-4 w-4 text-purple-400" />}
          label="Total Engagement"
          value={formatNumber(brands.reduce((acc, b) => acc + (b.total_engagement || 0), 0))}
          accent="purple"
        />
      </div>

      {/* ── Viral Leaderboard + Trend Sidebar ────────────────────────────── */}
      <div className="grid gap-4 lg:grid-cols-3">
        {/* Leaderboard */}
        <div className="lg:col-span-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <CardTitle className="text-sm font-semibold">Top Brands Leaderboard</CardTitle>
              <Link
                to="/competitor"
                className="flex items-center gap-1 text-xs text-muted-foreground hover:text-primary"
              >
                View all <ArrowRight className="h-3 w-3" />
              </Link>
            </CardHeader>
            <CardContent>
              {brandsLoading ? (
                <LoadingSpinner label="Loading brands…" />
              ) : brands.length === 0 ? (
                <EmptyState
                  title="No data yet"
                  description="Run a scrape job to populate the leaderboard."
                />
              ) : (
                <BrandTable brands={brands} />
              )}
            </CardContent>
          </Card>
        </div>

        {/* Trend Alerts sidebar */}
        <div className="space-y-3">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <CardTitle className="flex items-center gap-2 text-sm font-semibold">
                <Activity className="h-4 w-4 text-primary" />
                Trend Signals
                {unreadTrends > 0 && (
                  <span className="rounded-full bg-primary px-1.5 py-0.5 text-[10px] font-bold text-primary-foreground">
                    {unreadTrends}
                  </span>
                )}
              </CardTitle>
              <Link
                to="/trends"
                className="text-xs text-muted-foreground hover:text-primary"
              >
                All →
              </Link>
            </CardHeader>
            <CardContent className="space-y-2">
              {trends.length === 0 ? (
                <p className="text-xs text-muted-foreground">
                  No trend signals yet. Run a scrape job to start detecting trends.
                </p>
              ) : (
                trends.map((t: TrendAlert) => (
                  <TrendSignalCard key={t.id} alert={t} />
                ))
              )}
            </CardContent>
          </Card>

          {/* Quick nav to intelligence pages */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold">Intelligence Tools</CardTitle>
            </CardHeader>
            <CardContent className="space-y-1">
              {[
                { to: "/viral", icon: Flame, label: "Viral Gallery", desc: "Top performing posts" },
                { to: "/hooks", icon: Zap, label: "Hook Library", desc: "Caption frameworks" },
                { to: "/personas", icon: Users, label: "Audience Personas", desc: "Audience archetypes" },
              ].map((item) => (
                <Link
                  key={item.to}
                  to={item.to}
                  className="flex items-center gap-3 rounded-md p-2 transition-colors hover:bg-accent"
                >
                  <div className="flex h-7 w-7 items-center justify-center rounded-md bg-primary/10">
                    <item.icon className="h-3.5 w-3.5 text-primary" />
                  </div>
                  <div>
                    <p className="text-xs font-medium leading-tight">{item.label}</p>
                    <p className="text-[10px] text-muted-foreground">{item.desc}</p>
                  </div>
                </Link>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

// ── Sub-components ──────────────────────────────────────────────────────────

type TrendAlert = {
  id: string;
  title: string;
  description: string;
  velocity_score: number;
  momentum: string;
  trend_type: string;
  is_read: boolean;
};

function TrendSignalCard({ alert }: { alert: TrendAlert }) {
  const momentumClass =
    alert.momentum === "peak"
      ? "trend-badge-peak"
      : alert.momentum === "new"
      ? "trend-badge-new"
      : "trend-badge-rising";
  return (
    <div className="rounded-md border border-border bg-accent/40 p-2.5">
      <div className="mb-1 flex items-start justify-between gap-2">
        <p className="text-xs font-medium leading-tight">{alert.title}</p>
        <span className={momentumClass}>{alert.momentum}</span>
      </div>
      <p className="line-clamp-2 text-[11px] text-muted-foreground">
        {alert.description}
      </p>
      <div className="mt-1.5 flex items-center gap-1">
        <div className="h-1 flex-1 overflow-hidden rounded-full bg-muted">
          <div
            className="h-full rounded-full bg-primary"
            style={{ width: `${Math.min(alert.velocity_score, 100)}%` }}
          />
        </div>
        <span className="text-[10px] text-muted-foreground">
          {Math.round(alert.velocity_score)}
        </span>
      </div>
    </div>
  );
}

function IntelKpi({
  icon,
  label,
  value,
  accent,
}: {
  icon: React.ReactNode;
  label: string;
  value: React.ReactNode;
  accent: "green" | "gold" | "blue" | "purple";
}) {
  const bgMap = {
    green: "bg-primary/10",
    gold: "bg-gold/10",
    blue: "bg-blue-intel/10",
    purple: "bg-purple-intel/10",
  };
  return (
    <Card>
      <CardContent className="flex items-center gap-3 p-4">
        <div className={`rounded-md p-2 ${bgMap[accent]}`}>{icon}</div>
        <div className="min-w-0">
          <p className="text-[11px] text-muted-foreground">{label}</p>
          <p className="truncate text-base font-bold">{value}</p>
        </div>
      </CardContent>
    </Card>
  );
}
