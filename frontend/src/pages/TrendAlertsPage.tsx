import { Activity, CheckCheck } from "lucide-react";
import { EmptyState } from "@/components/common/EmptyState";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useTrends, useMarkTrendRead, useMarkAllTrendsRead } from "@/hooks/useIntelligence";

type TrendAlert = {
  id: string;
  trend_type: string;
  title: string;
  description: string;
  velocity_score: number;
  momentum: string;
  pct_change_7d: number;
  is_read: boolean;
  detected_at: string;
  evidence: Record<string, unknown>[];
};

const TREND_TYPE_ICONS: Record<string, string> = {
  format: "🎬",
  hook: "⚡",
  design: "🎨",
  hashtag: "#️⃣",
  creator: "👤",
  niche: "🎯",
  audience: "👥",
};

const MOMENTUM_LABELS: Record<string, { label: string; cls: string }> = {
  rising: { label: "Rising", cls: "trend-badge-rising" },
  peak:   { label: "Peak",   cls: "trend-badge-peak" },
  new:    { label: "New",    cls: "trend-badge-new" },
  declining: { label: "Declining", cls: "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold bg-muted text-muted-foreground border border-border" },
};

export function TrendAlertsPage() {
  const { data, isLoading } = useTrends({ limit: 50 });
  const markRead = useMarkTrendRead();
  const markAllRead = useMarkAllTrendsRead();

  const alerts: TrendAlert[] = data?.alerts ?? [];
  const unreadCount: number = data?.unread_count ?? 0;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Trend Alert Center"
        description="Real-time intelligence on emerging trends in Egyptian fashion content"
        actions={
          unreadCount > 0 ? (
            <Button
              size="sm"
              variant="outline"
              onClick={() => markAllRead.mutate()}
              disabled={markAllRead.isPending}
              className="gap-1.5"
            >
              <CheckCheck className="h-3.5 w-3.5" />
              Mark all read
            </Button>
          ) : undefined
        }
      />

      {/* Unread indicator */}
      {unreadCount > 0 && (
        <div className="flex items-center gap-2 rounded-lg border border-primary/30 bg-primary/5 px-4 py-2.5">
          <Activity className="h-4 w-4 text-primary" />
          <span className="text-sm font-medium">
            {unreadCount} new trend signal{unreadCount !== 1 ? "s" : ""}
          </span>
        </div>
      )}

      {isLoading ? (
        <LoadingSpinner label="Loading trend signals…" />
      ) : alerts.length === 0 ? (
        <EmptyState
          title="No trend signals yet"
          description="Trend signals are detected automatically when you analyze competitors and run scrape jobs."
        />
      ) : (
        <div className="space-y-3">
          {alerts.map((alert) => (
            <TrendAlertCard
              key={alert.id}
              alert={alert}
              onRead={() => {
                if (!alert.is_read) markRead.mutate(alert.id);
              }}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function TrendAlertCard({
  alert,
  onRead,
}: {
  alert: TrendAlert;
  onRead: () => void;
}) {
  const momentum = MOMENTUM_LABELS[alert.momentum] ?? MOMENTUM_LABELS.rising;
  const icon = TREND_TYPE_ICONS[alert.trend_type] ?? "📊";

  return (
    <Card
      className={`cursor-pointer transition-all hover:border-primary/30 ${!alert.is_read ? "border-primary/20" : ""}`}
      onClick={onRead}
    >
      <CardContent className="p-4">
        <div className="flex items-start gap-3">
          {/* Icon */}
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-accent text-lg">
            {icon}
          </div>

          {/* Content */}
          <div className="flex-1 min-w-0">
            <div className="mb-1 flex items-center gap-2 flex-wrap">
              <span className={momentum.cls}>{momentum.label}</span>
              <span className="text-[11px] text-muted-foreground capitalize">
                {alert.trend_type.replace("_", " ")}
              </span>
              {!alert.is_read && (
                <span className="inline-flex h-1.5 w-1.5 rounded-full bg-primary" />
              )}
            </div>
            <h3 className="text-sm font-semibold leading-snug">{alert.title}</h3>
            <p className="mt-1 text-xs text-muted-foreground leading-relaxed">
              {alert.description}
            </p>

            {/* Velocity bar */}
            <div className="mt-2 flex items-center gap-2">
              <div className="h-1.5 w-24 overflow-hidden rounded-full bg-muted">
                <div
                  className="h-full rounded-full bg-primary"
                  style={{ width: `${Math.min(alert.velocity_score, 100)}%` }}
                />
              </div>
              <span className="text-[11px] text-muted-foreground">
                Velocity {Math.round(alert.velocity_score)}
              </span>
              {alert.pct_change_7d !== 0 && (
                <span
                  className={`text-[11px] font-medium ${alert.pct_change_7d > 0 ? "text-primary" : "text-destructive"}`}
                >
                  {alert.pct_change_7d > 0 ? "+" : ""}{alert.pct_change_7d.toFixed(0)}%
                </span>
              )}
              <span className="ml-auto text-[10px] text-muted-foreground">
                {new Date(alert.detected_at).toLocaleDateString()}
              </span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
