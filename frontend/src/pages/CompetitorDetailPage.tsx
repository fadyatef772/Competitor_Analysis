import { useParams, useNavigate } from "react-router-dom";
import {
  ArrowLeft, RefreshCw, Zap, TrendingUp, Users, BarChart2,
  Clock, Calendar, Hash, Sparkles, AlertCircle, Instagram,
  MessageCircle, Heart, CheckCircle2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { useCompetitorAnalysis, useAnalyzeCompetitor } from "@/hooks/useCompetitor";
import type { CompetitorAnalysis } from "@/types/competitor";
import { cn } from "@/lib/utils";

// ── Helpers ──────────────────────────────────────────────────────────────────

function fmt(n: number, decimals = 0) {
  return n.toLocaleString(undefined, { maximumFractionDigits: decimals });
}

function fmtFollowers(n: number) {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return String(n);
}

// ── Sub-components ────────────────────────────────────────────────────────────

function ScoreGauge({ value, label, color, subtitle }: {
  value: number; label: string; color: string; subtitle?: string;
}) {
  const r = 40;
  const circ = 2 * Math.PI * r;
  const fill = (Math.min(value, 100) / 100) * circ;
  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative h-24 w-24">
        <svg className="h-full w-full -rotate-90" viewBox="0 0 96 96">
          <circle cx="48" cy="48" r={r} fill="none" stroke="currentColor" strokeWidth="8" className="text-muted/20" />
          <circle cx="48" cy="48" r={r} fill="none" stroke={color} strokeWidth="8"
            strokeDasharray={`${fill} ${circ}`} strokeLinecap="round"
            className="transition-all duration-1000" />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xl font-bold leading-none">{Math.round(value)}</span>
          <span className="text-[10px] text-muted-foreground">/100</span>
        </div>
      </div>
      <div className="text-center">
        <p className="text-sm font-semibold">{label}</p>
        {subtitle && <p className="text-xs text-muted-foreground">{subtitle}</p>}
      </div>
    </div>
  );
}

function MetricCard({ icon: Icon, label, value, sub, color }: {
  icon: React.ElementType; label: string; value: string; sub?: string; color?: string;
}) {
  return (
    <Card className="relative overflow-hidden">
      <div className={cn("absolute top-0 right-0 h-16 w-16 rounded-bl-full opacity-10", color ?? "bg-primary")} />
      <CardContent className="p-4">
        <div className="flex items-center gap-2 text-muted-foreground mb-2">
          <Icon className="h-4 w-4" />
          <span className="text-xs">{label}</span>
        </div>
        <p className="text-2xl font-bold tracking-tight">{value}</p>
        {sub && <p className="text-xs text-muted-foreground mt-0.5">{sub}</p>}
      </CardContent>
    </Card>
  );
}

function DNABar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs">
        <span className="text-muted-foreground">{label}</span>
        <span className="font-medium">{value}%</span>
      </div>
      <div className="h-1.5 w-full rounded-full bg-muted/30">
        <div className={cn("h-full rounded-full transition-all duration-700", color)}
          style={{ width: `${Math.min(value, 100)}%` }} />
      </div>
    </div>
  );
}

function AnalysisInProgress({ username }: { username: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 gap-4">
      <div className="relative">
        <div className="h-16 w-16 rounded-full border-4 border-primary/20 border-t-primary animate-spin" />
        <Instagram className="absolute inset-0 m-auto h-6 w-6 text-primary" />
      </div>
      <div className="text-center">
        <p className="font-semibold text-lg">Analyzing @{username}</p>
        <p className="text-muted-foreground text-sm mt-1">Scraping profile, detecting viral patterns, generating insights…</p>
      </div>
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────────────

export function CompetitorDetailPage() {
  const { username = "" } = useParams<{ username: string }>();
  const navigate = useNavigate();
  const { data, isLoading } = useCompetitorAnalysis(username);
  const reanalyze = useAnalyzeCompetitor();

  if (isLoading) return <div className="flex justify-center py-20"><LoadingSpinner /></div>;
  if (!data) return (
    <div className="flex flex-col items-center gap-4 py-20 text-muted-foreground">
      <AlertCircle className="h-8 w-8" />
      <p>Analysis not found</p>
      <Button variant="outline" onClick={() => navigate("/competitor")}>Go back</Button>
    </div>
  );

  const isActive = ["pending", "scraping", "analyzing"].includes(data.status);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={() => navigate("/competitor")}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h1 className="text-xl font-bold flex items-center gap-2">
              <Instagram className="h-5 w-5 text-violet-400" />
              @{data.username}
              {data.is_business && <Badge variant="secondary" className="text-xs">Business</Badge>}
            </h1>
            {data.full_name && <p className="text-sm text-muted-foreground">{data.full_name}</p>}
          </div>
        </div>
        <Button variant="outline" size="sm" onClick={() => reanalyze.mutate(username)} disabled={isActive || reanalyze.isPending}>
          <RefreshCw className={cn("h-4 w-4", isActive && "animate-spin")} />
          {isActive ? "Analyzing…" : "Re-analyze"}
        </Button>
      </div>

      {isActive && <AnalysisInProgress username={username} />}

      {data.status === "failed" && (
        <Card className="border-destructive/30 bg-destructive/5">
          <CardContent className="flex items-center gap-3 p-4">
            <AlertCircle className="h-5 w-5 text-destructive shrink-0" />
            <div>
              <p className="font-medium text-sm">Analysis failed</p>
              <p className="text-xs text-muted-foreground">{data.error_message ?? "Unknown error"}</p>
            </div>
          </CardContent>
        </Card>
      )}

      {data.status === "completed" && <CompletedAnalysis data={data} />}
    </div>
  );
}

function CompletedAnalysis({ data }: { data: CompetitorAnalysis }) {
  const dna = data.content_dna ?? {};
  const insights = data.ai_insights ?? {};
  const tone = dna.primary_tone ?? "lifestyle";
  const TONE_COLOR: Record<string, string> = {
    promotional: "bg-orange-500/15 text-orange-400",
    inspirational: "bg-pink-500/15 text-pink-400",
    lifestyle: "bg-cyan-500/15 text-cyan-400",
    engagement: "bg-green-500/15 text-green-400",
  };

  return (
    <div className="space-y-6">
      {/* Scores + Profile */}
      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-1 bg-gradient-to-br from-violet-500/5 via-blue-500/5 to-transparent border-violet-500/20">
          <CardContent className="p-6">
            <div className="flex justify-around">
              <ScoreGauge value={data.viral_score} label="Viral Score" color="#8b5cf6" subtitle="Top content" />
              <ScoreGauge value={data.engagement_score} label="Engagement" color="#06b6d4" subtitle="Avg ER" />
            </div>
            {data.biography && (
              <p className="mt-4 text-xs text-muted-foreground line-clamp-3 text-center border-t pt-3">{data.biography}</p>
            )}
          </CardContent>
        </Card>

        <div className="lg:col-span-2 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <MetricCard icon={Users} label="Followers" value={fmtFollowers(data.followers)}
            sub={`${fmtFollowers(data.following)} following`} color="bg-violet-500" />
          <MetricCard icon={BarChart2} label="Avg ER" value={`${data.avg_engagement_rate.toFixed(2)}%`}
            sub="per post" color="bg-cyan-500" />
          <MetricCard icon={Heart} label="Avg Likes" value={fmt(data.avg_likes)}
            sub="per post" color="bg-rose-500" />
          <MetricCard icon={Clock} label="Posts/days" value={data.posting_frequency_days ? `${data.posting_frequency_days.toFixed(1)}d` : "—"}
            sub={data.best_posting_day ? `Best: ${data.best_posting_day}` : undefined}
            color="bg-amber-500" />
        </div>
      </div>

      {/* Viral posts + Content DNA */}
      <div className="grid gap-4 lg:grid-cols-2">
        {/* Viral Posts */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Zap className="h-4 w-4 text-violet-400" />
              Top Viral Posts
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {data.viral_posts.length === 0 ? (
              <p className="text-xs text-muted-foreground">No post data available</p>
            ) : (
              data.viral_posts.map((p, i) => (
                <div key={p.post_id ?? i}
                  className="flex gap-3 p-3 rounded-lg bg-muted/30 hover:bg-muted/50 transition-colors">
                  <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-violet-500/10 text-xs font-bold text-violet-400">
                    {i + 1}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-xs line-clamp-2 text-muted-foreground">{p.caption || "No caption"}</p>
                    <div className="mt-1.5 flex items-center gap-3 text-xs">
                      <span className="flex items-center gap-1"><Heart className="h-3 w-3 text-rose-400" />{fmt(p.likes)}</span>
                      <span className="flex items-center gap-1"><MessageCircle className="h-3 w-3 text-blue-400" />{fmt(p.comments_count)}</span>
                      <span className="ml-auto font-semibold text-violet-400">{p.engagement_rate.toFixed(2)}% ER</span>
                    </div>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Content DNA */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <TrendingUp className="h-4 w-4 text-cyan-400" />
              Content DNA
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-1.5">
              <Badge className={cn("text-xs", TONE_COLOR[tone] ?? "bg-muted text-muted-foreground")}>
                {tone} tone
              </Badge>
              {dna.signals?.bilingual && <Badge variant="outline" className="text-xs">🌍 Bilingual</Badge>}
              {dna.signals?.emoji_heavy && <Badge variant="outline" className="text-xs">😊 Emoji heavy</Badge>}
              {dna.signals?.cta_driven && <Badge variant="outline" className="text-xs">📢 CTA-driven</Badge>}
              {dna.signals?.hashtag_heavy && <Badge variant="outline" className="text-xs">#️⃣ Hashtag heavy</Badge>}
            </div>
            <div className="space-y-3">
              <DNABar label="Emoji usage" value={dna.emoji_usage_pct ?? 0} color="bg-amber-500" />
              <DNABar label="Arabic content" value={dna.arabic_content_pct ?? 0} color="bg-emerald-500" />
              <DNABar label="CTA in posts" value={dna.cta_usage_pct ?? 0} color="bg-violet-500" />
            </div>
            <div className="flex items-center justify-between text-xs text-muted-foreground pt-1 border-t">
              <span>Avg caption length: <strong className="text-foreground">{dna.avg_caption_length ?? 0} chars</strong></span>
              <span>Avg hashtags: <strong className="text-foreground">{dna.avg_hashtags_per_post ?? 0}</strong></span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Hashtag Cloud + AI Insights */}
      <div className="grid gap-4 lg:grid-cols-2">
        {/* Hashtags */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Hash className="h-4 w-4 text-emerald-400" />
              Top Hashtags
            </CardTitle>
          </CardHeader>
          <CardContent>
            {data.top_hashtags.length === 0 ? (
              <p className="text-xs text-muted-foreground">No hashtag data</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {data.top_hashtags.slice(0, 20).map((h) => {
                  const max = data.top_hashtags[0]?.count ?? 1;
                  const pct = h.count / max;
                  const size = pct > 0.7 ? "text-sm" : pct > 0.4 ? "text-xs" : "text-[11px]";
                  return (
                    <span key={h.tag}
                      className={cn("px-2 py-0.5 rounded-full border border-emerald-500/20 bg-emerald-500/10 text-emerald-400 font-medium", size)}>
                      {h.tag}
                      <span className="ml-1 text-muted-foreground text-[10px]">{h.count}</span>
                    </span>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>

        {/* AI Insights */}
        <Card className="bg-gradient-to-br from-amber-500/5 to-transparent border-amber-500/20">
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Sparkles className="h-4 w-4 text-amber-400" />
              AI Insights
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            {insights.ai_summary && (
              <p className="text-muted-foreground leading-relaxed italic border-l-2 border-amber-400/40 pl-3">
                {insights.ai_summary}
              </p>
            )}
            {insights.strengths && insights.strengths.length > 0 && (
              <div>
                <p className="font-medium text-xs text-emerald-400 mb-1.5 uppercase tracking-wide">Strengths</p>
                <ul className="space-y-1">
                  {insights.strengths.map((s, i) => (
                    <li key={i} className="flex items-start gap-2 text-xs text-muted-foreground">
                      <CheckCircle2 className="h-3 w-3 text-emerald-400 mt-0.5 shrink-0" />
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {insights.opportunities && insights.opportunities.length > 0 && (
              <div>
                <p className="font-medium text-xs text-violet-400 mb-1.5 uppercase tracking-wide">Opportunities</p>
                <ul className="space-y-1">
                  {insights.opportunities.map((o, i) => (
                    <li key={i} className="flex items-start gap-2 text-xs text-muted-foreground">
                      <TrendingUp className="h-3 w-3 text-violet-400 mt-0.5 shrink-0" />
                      {o}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {insights.best_posting_time?.day && (
              <div className="flex items-center gap-2 text-xs bg-muted/30 rounded-lg p-2.5">
                <Calendar className="h-3.5 w-3.5 text-cyan-400 shrink-0" />
                <span className="text-muted-foreground">Best time to post:</span>
                <span className="font-medium">{insights.best_posting_time.day} {insights.best_posting_time.hour}</span>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
