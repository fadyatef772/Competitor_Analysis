import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, Trash2, TrendingUp, Zap, Clock, RefreshCw, Instagram } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState } from "@/components/common/EmptyState";
import { useCompetitorList, useAnalyzeCompetitor, useDeleteCompetitor } from "@/hooks/useCompetitor";
import type { CompetitorAnalysis } from "@/types/competitor";
import { cn } from "@/lib/utils";

const STATUS_CONFIG = {
  pending:   { label: "Pending",   color: "bg-slate-500/15 text-slate-400",   dot: "bg-slate-400" },
  scraping:  { label: "Scraping",  color: "bg-blue-500/15 text-blue-400",     dot: "bg-blue-400 animate-pulse" },
  analyzing: { label: "Analyzing", color: "bg-violet-500/15 text-violet-400", dot: "bg-violet-400 animate-pulse" },
  completed: { label: "Completed", color: "bg-emerald-500/15 text-emerald-400", dot: "bg-emerald-400" },
  failed:    { label: "Failed",    color: "bg-red-500/15 text-red-400",        dot: "bg-red-400" },
} as const;

function StatusBadge({ status }: { status: CompetitorAnalysis["status"] }) {
  const cfg = STATUS_CONFIG[status] ?? STATUS_CONFIG.pending;
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium", cfg.color)}>
      <span className={cn("h-1.5 w-1.5 rounded-full", cfg.dot)} />
      {cfg.label}
    </span>
  );
}

function ScoreRing({ value, label, color }: { value: number; label: string; color: string }) {
  const r = 26;
  const circ = 2 * Math.PI * r;
  const fill = (value / 100) * circ;
  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative h-16 w-16">
        <svg className="h-full w-full -rotate-90" viewBox="0 0 64 64">
          <circle cx="32" cy="32" r={r} fill="none" stroke="currentColor" strokeWidth="5" className="text-muted/20" />
          <circle cx="32" cy="32" r={r} fill="none" stroke={color} strokeWidth="5"
            strokeDasharray={`${fill} ${circ}`} strokeLinecap="round" className="transition-all duration-700" />
        </svg>
        <span className="absolute inset-0 flex items-center justify-center text-sm font-bold">
          {value}
        </span>
      </div>
      <span className="text-xs text-muted-foreground">{label}</span>
    </div>
  );
}

function AnalysisCard({ analysis, onView, onDelete }: {
  analysis: CompetitorAnalysis;
  onView: () => void;
  onDelete: () => void;
}) {
  const isActive = ["pending", "scraping", "analyzing"].includes(analysis.status);
  return (
    <Card className="group relative overflow-hidden transition-all hover:shadow-md hover:border-primary/30 cursor-pointer" onClick={onView}>
      <div className="absolute inset-0 bg-gradient-to-br from-primary/3 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
      <CardContent className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-violet-500/20 to-blue-500/20 border border-violet-500/20">
              <Instagram className="h-5 w-5 text-violet-400" />
            </div>
            <div className="min-w-0">
              <p className="font-semibold truncate">@{analysis.username}</p>
              {analysis.full_name && (
                <p className="text-xs text-muted-foreground truncate">{analysis.full_name}</p>
              )}
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <StatusBadge status={analysis.status} />
            <Button variant="ghost" size="icon" className="h-7 w-7 opacity-0 group-hover:opacity-100"
              onClick={(e) => { e.stopPropagation(); onDelete(); }}>
              <Trash2 className="h-3.5 w-3.5 text-destructive" />
            </Button>
          </div>
        </div>

        {analysis.status === "completed" && (
          <div className="mt-4 flex items-center justify-between">
            <div className="flex gap-4">
              <ScoreRing value={Math.round(analysis.viral_score)} label="Viral" color="#8b5cf6" />
              <ScoreRing value={Math.round(analysis.engagement_score)} label="Engagement" color="#06b6d4" />
            </div>
            <div className="text-right space-y-1">
              {analysis.followers > 0 && (
                <div className="text-sm font-medium">{analysis.followers.toLocaleString()} <span className="text-muted-foreground text-xs">followers</span></div>
              )}
              {analysis.avg_engagement_rate > 0 && (
                <div className="text-sm font-medium">{analysis.avg_engagement_rate.toFixed(2)}% <span className="text-muted-foreground text-xs">avg ER</span></div>
              )}
            </div>
          </div>
        )}

        {isActive && (
          <div className="mt-3 flex items-center gap-2 text-xs text-muted-foreground">
            <RefreshCw className="h-3 w-3 animate-spin" />
            <span>Analysis in progress…</span>
          </div>
        )}

        {analysis.status === "failed" && analysis.error_message && (
          <p className="mt-2 text-xs text-destructive line-clamp-2">{analysis.error_message}</p>
        )}

        <div className="mt-3 flex items-center gap-1 text-xs text-muted-foreground">
          <Clock className="h-3 w-3" />
          <span>{new Date(analysis.updated_at).toLocaleDateString()}</span>
        </div>
      </CardContent>
    </Card>
  );
}

export function CompetitorPage() {
  const [input, setInput] = useState("");
  const navigate = useNavigate();
  const { data, isLoading } = useCompetitorList();
  const analyze = useAnalyzeCompetitor();
  const remove = useDeleteCompetitor();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const result = await analyze.mutateAsync(input.trim());
    navigate(`/competitor/${result.username}`);
  };

  const analyses = data?.analyses ?? [];

  return (
    <div className="space-y-8">
      <PageHeader
        title="Competitor Intelligence"
        description="Analyze any public Instagram profile — viral patterns, content DNA, AI-powered insights."
      />

      {/* Search */}
      <Card className="border-primary/20 bg-gradient-to-br from-card to-primary/5">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <Zap className="h-4 w-4 text-primary" />
            Analyze a competitor
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex gap-2">
            <div className="relative flex-1">
              <span className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground text-sm">@</span>
              <Input
                className="pl-7"
                placeholder="username  or  instagram.com/username"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={analyze.isPending}
              />
            </div>
            <Button type="submit" disabled={analyze.isPending || !input.trim()}>
              {analyze.isPending ? (
                <><RefreshCw className="h-4 w-4 animate-spin" /> Analyzing…</>
              ) : (
                <><Search className="h-4 w-4" /> Analyze</>
              )}
            </Button>
          </form>
          <p className="mt-2 text-xs text-muted-foreground">
            Try: <button className="underline hover:text-foreground" onClick={() => setInput("zeenayeg")}>zeenayeg</button>,{" "}
            <button className="underline hover:text-foreground" onClick={() => setInput("modashe_official")}>modashe_official</button>,{" "}
            <button className="underline hover:text-foreground" onClick={() => setInput("cairo_gents")}>cairo_gents</button>
          </p>
        </CardContent>
      </Card>

      {/* List */}
      {isLoading ? (
        <div className="flex justify-center py-8 text-muted-foreground text-sm">Loading…</div>
      ) : analyses.length === 0 ? (
        <EmptyState
          title="No analyses yet"
          description="Enter an Instagram username above to get started."
          icon={<TrendingUp className="h-10 w-10 text-muted-foreground/40" />}
        />
      ) : (
        <div>
          <h2 className="text-sm font-medium text-muted-foreground mb-3">
            {analyses.length} competitor{analyses.length !== 1 ? "s" : ""} analyzed
          </h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {analyses.map((a) => (
              <AnalysisCard
                key={a.id}
                analysis={a}
                onView={() => navigate(`/competitor/${a.username}`)}
                onDelete={() => remove.mutate(a.username)}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
