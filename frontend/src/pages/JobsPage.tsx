import { useState } from "react";
import type { ReactNode } from "react";
import {
  Activity,
  Brain,
  Flame,
  Loader2,
  Plus,
  Radar,
  Search,
} from "lucide-react";

import { EmptyState } from "@/components/common/EmptyState";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { BrandDiscoveryCard, type DiscoveredBrand } from "@/components/intelligence/BrandDiscoveryCard";
import { JobPipelineCard } from "@/components/intelligence/JobPipelineCard";
import {
  PostIntelligencePanel,
  type ViralPostDetail,
} from "@/components/intelligence/PostIntelligencePanel";
import { HookTypeBadge } from "@/components/intelligence/HookTypeBadge";
import { ScoreRing } from "@/components/ui/score-ring";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useCreateJob, useDeleteJob, useJobs } from "@/hooks/useJobs";
import {
  useNicheScans,
  useStartNicheScan,
  useViralGallery,
} from "@/hooks/useIntelligence";
import { type Category } from "@/lib/constants";
import { cn, formatNumber, formatRelativeTime } from "@/lib/utils";

// ── Types ─────────────────────────────────────────────────────────────────────

type CenterTab = "radar" | "pipeline" | "gallery";

interface NicheScan {
  id: string;
  niche: string;
  status: string;
  created_at: string;
  completed_at?: string | null;
  results?: { top_brands?: DiscoveredBrand[]; brand_count?: number } | null;
}

const HOOK_TYPES = [
  "curiosity", "emotional", "social_proof", "storytelling",
  "urgency", "exclusivity", "transformation", "question", "controversy", "direct",
] as const;

const SORT_OPTIONS = [
  { value: "viral_score", label: "Viral Score" },
  { value: "engagement_score", label: "Engagement" },
  { value: "likes", label: "Likes" },
  { value: "posted_at", label: "Most Recent" },
];

// ── Main Page ─────────────────────────────────────────────────────────────────

export function JobsPage() {
  const [activeTab, setActiveTab] = useState<CenterTab>("radar");
  const [selectedPost, setSelectedPost] = useState<ViralPostDetail | null>(null);

  return (
    <div className="flex h-[calc(100vh-6rem)] flex-col gap-4 overflow-hidden">
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <div className="flex shrink-0 items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/15">
            <Brain className="h-4 w-4 text-primary" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-foreground">
              Intelligence Command Center
            </h1>
            <p className="text-xs text-muted-foreground">
              Discover brands · run pipelines · reverse-engineer virality
            </p>
          </div>
          <span className="live-indicator ml-1" />
        </div>
      </div>

      {/* ── Tab bar ────────────────────────────────────────────────────── */}
      <div className="flex shrink-0 gap-1 rounded-lg border border-border bg-card p-1">
        <TabButton
          id="radar"
          active={activeTab}
          icon={<Radar className="h-3.5 w-3.5" />}
          label="Radar"
          sub="Brand Discovery"
          onClick={setActiveTab}
        />
        <TabButton
          id="pipeline"
          active={activeTab}
          icon={<Activity className="h-3.5 w-3.5" />}
          label="Pipeline"
          sub="Scrape Jobs"
          onClick={setActiveTab}
        />
        <TabButton
          id="gallery"
          active={activeTab}
          icon={<Flame className="h-3.5 w-3.5" />}
          label="Viral Gallery"
          sub="Post Intelligence"
          onClick={setActiveTab}
        />
      </div>

      {/* ── Content + side panel ───────────────────────────────────────── */}
      <div className="flex min-h-0 flex-1 gap-4 overflow-hidden">
        {/* Main content */}
        <div
          className={cn(
            "min-w-0 flex-1 overflow-y-auto",
            selectedPost ? "hidden lg:block" : ""
          )}
        >
          {activeTab === "radar" && <RadarTab />}
          {activeTab === "pipeline" && <PipelineTab />}
          {activeTab === "gallery" && (
            <GalleryTab
              selectedPostId={selectedPost?.id}
              onSelectPost={(post) => {
                setSelectedPost(post);
                setActiveTab("gallery");
              }}
            />
          )}
        </div>

        {/* Intelligence panel */}
        {selectedPost && (
          <div className="w-full shrink-0 overflow-hidden rounded-lg border border-primary/20 bg-card lg:w-96">
            <PostIntelligencePanel
              post={selectedPost}
              onClose={() => setSelectedPost(null)}
            />
          </div>
        )}
      </div>
    </div>
  );
}

// ── Tab button helper ─────────────────────────────────────────────────────────

function TabButton({
  id,
  active,
  icon,
  label,
  sub,
  onClick,
}: {
  id: CenterTab;
  active: CenterTab;
  icon: ReactNode;
  label: string;
  sub: string;
  onClick: (id: CenterTab) => void;
}) {
  const isActive = active === id;
  return (
    <button
      onClick={() => onClick(id)}
      className={cn(
        "flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2 text-sm transition-all",
        isActive
          ? "bg-primary/15 font-semibold text-primary shadow-sm"
          : "text-muted-foreground hover:bg-accent hover:text-foreground"
      )}
    >
      {icon}
      <span className="hidden sm:inline">{label}</span>
      <span className="hidden text-[10px] font-normal opacity-60 md:inline">· {sub}</span>
    </button>
  );
}

// ── Radar Tab ─────────────────────────────────────────────────────────────────

function RadarTab() {
  const [niche, setNiche] = useState("");
  const startScan = useStartNicheScan();
  const { data, isLoading } = useNicheScans(10);

  const scans: NicheScan[] = data?.scans ?? [];
  const latestScan = scans[0];
  const topBrands: DiscoveredBrand[] = latestScan?.results?.top_brands ?? [];
  const isScanning = latestScan && ACTIVE_SCAN_STATUSES.has(latestScan.status);

  const handleScan = () => {
    const q = niche.trim();
    if (!q) return;
    startScan.mutate({ niche: q });
    setNiche("");
  };

  return (
    <div className="space-y-6 pb-4">
      {/* Search bar */}
      <div className="rounded-lg border border-border bg-card p-4">
        <p className="mb-3 text-xs font-semibold uppercase tracking-widest text-muted-foreground">
          Discover Competitors
        </p>
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              value={niche}
              onChange={(e) => setNiche(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleScan()}
              placeholder="Enter niche, e.g. hijab fashion, Egyptian streetwear…"
              className="pl-9"
            />
          </div>
          <Button
            onClick={handleScan}
            disabled={!niche.trim() || startScan.isPending}
            className="gap-1.5 shrink-0"
          >
            {startScan.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Radar className="h-4 w-4" />
            )}
            Scan
          </Button>
        </div>
        {isScanning && (
          <div className="mt-3 flex items-center gap-2 text-xs text-primary">
            <Loader2 className="h-3 w-3 animate-spin" />
            Scanning Instagram for "{latestScan.niche}"…
          </div>
        )}
      </div>

      {/* Scan history */}
      {isLoading ? (
        <LoadingSpinner />
      ) : scans.length === 0 ? (
        <EmptyState
          title="No scans yet"
          description="Enter a niche above to discover top Egyptian fashion brands on Instagram."
        />
      ) : (
        <>
          {/* Latest scan results */}
          {topBrands.length > 0 && (
            <div>
              <div className="mb-3 flex items-center justify-between">
                <p className="text-sm font-semibold text-foreground">
                  Top Brands — {latestScan.niche}
                </p>
                <span className="text-[11px] text-muted-foreground">
                  {formatRelativeTime(latestScan.completed_at ?? latestScan.created_at)}
                </span>
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
                {topBrands.map((brand, i) => (
                  <BrandDiscoveryCard
                    key={brand.username}
                    brand={brand}
                    rank={i + 1}
                  />
                ))}
              </div>
            </div>
          )}

          {/* Past scans */}
          {scans.length > 1 && (
            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-widest text-muted-foreground">
                Past Scans
              </p>
              <div className="space-y-2">
                {scans.slice(1).map((scan) => (
                  <div
                    key={scan.id}
                    className="flex items-center justify-between rounded-lg border border-border bg-card px-3 py-2"
                  >
                    <div>
                      <span className="text-sm font-medium text-foreground">{scan.niche}</span>
                      <span className="ml-2 text-[11px] text-muted-foreground">
                        {scan.results?.brand_count ?? 0} brands found
                      </span>
                    </div>
                    <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
                      <ScanStatusPill status={scan.status} />
                      <span>{formatRelativeTime(scan.created_at)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

const ACTIVE_SCAN_STATUSES = new Set(["pending", "scanning", "analyzing"]);

function ScanStatusPill({ status }: { status: string }) {
  const map: Record<string, string> = {
    pending:   "bg-muted text-muted-foreground",
    scanning:  "bg-blue-intel/10 text-blue-intel",
    analyzing: "bg-purple-intel/10 text-purple-intel",
    completed: "bg-primary/10 text-primary",
    failed:    "bg-destructive/10 text-destructive",
  };
  return (
    <span className={cn("rounded-full px-2 py-0.5 text-[10px] font-medium capitalize", map[status] ?? map.pending)}>
      {status}
    </span>
  );
}

// ── Pipeline Tab ──────────────────────────────────────────────────────────────

function PipelineTab() {
  const [category, setCategory] = useState<Category>("women");
  const { data, isLoading } = useJobs();
  const createJob = useCreateJob();
  const deleteJob = useDeleteJob();

  const jobs = data?.jobs ?? [];

  return (
    <div className="space-y-4 pb-4">
      {/* New job row */}
      <div className="flex items-center gap-2 rounded-lg border border-border bg-card p-3">
        <Select value={category} onValueChange={(v) => setCategory(v as Category)}>
          <SelectTrigger className="w-32">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="women">Women</SelectItem>
            <SelectItem value="men">Men</SelectItem>
          </SelectContent>
        </Select>
        <Button
          onClick={() => createJob.mutate({ category })}
          disabled={createJob.isPending}
          className="gap-1.5"
        >
          {createJob.isPending ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Plus className="h-4 w-4" />
          )}
          {createJob.isPending ? "Starting…" : "New Pipeline"}
        </Button>
        <p className="ml-auto text-[11px] text-muted-foreground">
          Runs full scrape → rank → filter → analyze pipeline
        </p>
      </div>

      {/* Job list */}
      {isLoading ? (
        <LoadingSpinner />
      ) : jobs.length === 0 ? (
        <EmptyState
          title="No pipeline jobs yet"
          description="Start a pipeline job to scrape, rank, and analyze Egyptian fashion brands."
        />
      ) : (
        <div className="space-y-3">
          {jobs.map((job) => (
            <JobPipelineCard
              key={job.id}
              job={job}
              onDelete={deleteJob.mutate}
              isDeleting={deleteJob.isPending}
            />
          ))}
        </div>
      )}
    </div>
  );
}

// ── Gallery Tab ───────────────────────────────────────────────────────────────

function GalleryTab({
  selectedPostId,
  onSelectPost,
}: {
  selectedPostId?: string;
  onSelectPost: (post: ViralPostDetail) => void;
}) {
  const [hookFilter, setHookFilter] = useState<string>("all");
  const [sortBy, setSortBy] = useState("viral_score");

  const { data, isLoading } = useViralGallery({
    sort_by: sortBy,
    hook_type: hookFilter !== "all" ? hookFilter : undefined,
    limit: 40,
  });
  const posts: ViralPostDetail[] = data?.posts ?? [];

  return (
    <div className="space-y-4 pb-4">
      {/* Controls */}
      <div className="flex flex-wrap items-center gap-2">
        <Select value={sortBy} onValueChange={setSortBy}>
          <SelectTrigger className="w-36">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {SORT_OPTIONS.map((o) => (
              <SelectItem key={o.value} value={o.value}>
                {o.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {/* Hook filter pills */}
        <div className="flex flex-1 flex-wrap gap-1">
          <button
            onClick={() => setHookFilter("all")}
            className={cn(
              "rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition-all",
              hookFilter === "all"
                ? "border-primary bg-primary/15 text-primary"
                : "border-border text-muted-foreground hover:border-primary/40 hover:text-foreground"
            )}
          >
            All
          </button>
          {HOOK_TYPES.map((ht) => (
            <button
              key={ht}
              onClick={() => setHookFilter(hookFilter === ht ? "all" : ht)}
              className={cn(
                "rounded-full border px-2 py-0.5 text-[10px] font-medium capitalize transition-all",
                hookFilter === ht
                  ? "border-primary bg-primary/15 text-primary"
                  : "border-border text-muted-foreground hover:border-primary/40 hover:text-foreground"
              )}
            >
              {ht.replace("_", " ")}
            </button>
          ))}
        </div>
      </div>

      {/* Grid */}
      {isLoading ? (
        <LoadingSpinner />
      ) : posts.length === 0 ? (
        <EmptyState
          title="No viral posts yet"
          description="Run a pipeline job to populate the viral gallery with analyzed posts."
        />
      ) : (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-4">
          {posts.map((post) => (
            <ViralPostCard
              key={post.id}
              post={post}
              isSelected={post.id === selectedPostId}
              onClick={() => onSelectPost(post)}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function ViralPostCard({
  post,
  isSelected,
  onClick,
}: {
  post: ViralPostDetail;
  isSelected: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "group relative flex flex-col overflow-hidden rounded-lg border text-left transition-all",
        isSelected
          ? "border-primary shadow-lg shadow-primary/10 ring-1 ring-primary"
          : "border-border hover:border-primary/40 hover:shadow-md"
      )}
    >
      {/* Thumbnail */}
      <div className="relative aspect-square w-full overflow-hidden bg-muted">
        {post.image_url ? (
          <img
            src={post.image_url}
            alt=""
            className="h-full w-full object-cover transition-transform duration-200 group-hover:scale-105"
            loading="lazy"
            onError={(e) => {
              (e.target as HTMLImageElement).style.display = "none";
            }}
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-2xl">
            {post.is_video ? "🎬" : "📷"}
          </div>
        )}

        {/* Overlay badges */}
        <div className="absolute right-1.5 top-1.5">
          <ScoreRing score={post.viral_score} size={36} strokeWidth={3} />
        </div>
        {post.is_video && (
          <div className="absolute bottom-1.5 left-1.5 rounded bg-black/60 px-1 py-0.5 text-[9px] font-medium text-white">
            REEL
          </div>
        )}
      </div>

      {/* Info */}
      <div className="flex flex-col gap-1 bg-card p-2">
        <div className="flex items-center justify-between gap-1">
          <span className="truncate font-mono text-[10px] text-muted-foreground">
            @{post.username}
          </span>
          <HookTypeBadge hookType={post.hook_type} className="shrink-0 text-[9px]" />
        </div>
        <div className="flex gap-2 text-[10px] text-muted-foreground">
          <span>❤️ {formatNumber(post.likes)}</span>
          <span>💬 {formatNumber(post.comments_count)}</span>
        </div>
      </div>

      {/* Selected indicator */}
      {isSelected && (
        <div className="absolute inset-x-0 bottom-0 h-0.5 bg-primary" />
      )}
    </button>
  );
}
