// Instagram Intelligence — the front door to the connected AI ecosystem.
//
// One page, four flows:
//   1. Discover           niche → top brands → drill into one
//   2. Top Viral          top N viral posts of a brand, each with AI prompts
//   3. Similar Posts      pick one post → semantic + visual matches
//   4. Generate Content   niche + hook + persona → AI content brief
//
// Every scrape from this page funnels through the backend EcosystemWriter,
// which means the Viral Gallery, Hook Library, and Personas pages pick up
// fresh data without any extra wiring — the ecosystem is shared.

import { useState } from "react";
import {
  Compass,
  Flame,
  Layers,
  Loader2,
  Search,
  Sparkles,
  Wand2,
} from "lucide-react";

import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn, formatNumber } from "@/lib/utils";
import {
  useDiscoverBrands,
  useGenerateContent,
  useSimilarPosts,
  useTopViralPosts,
} from "@/hooks/useInstagram";
import type {
  DiscoveredBrand,
  ScrapedPost,
  SimilarPostMatch,
} from "@/types/instagram";

// ── Niche preset chips ─────────────────────────────────────────────────────

const NICHE_PRESETS = [
  "Hijab Fashion",
  "Streetwear",
  "Luxury Fashion",
  "Skincare",
  "Sportswear",
  "Perfumes",
  "Coffee",
  "Restaurants",
];

const HOOK_TYPES = [
  "curiosity",
  "emotional",
  "social_proof",
  "storytelling",
  "direct",
  "urgency",
  "exclusivity",
  "transformation",
  "question",
  "controversy",
];

// ── Tabs ───────────────────────────────────────────────────────────────────

type Tab = "discover" | "viral" | "similar" | "generate";

const TABS: { id: Tab; label: string; icon: React.ElementType }[] = [
  { id: "discover", label: "Discover",          icon: Compass },
  { id: "viral",    label: "Top Viral",         icon: Flame },
  { id: "similar",  label: "Similar Posts",     icon: Layers },
  { id: "generate", label: "Generate Content",  icon: Wand2 },
];

// ─────────────────────────────────────────────────────────────────────────────
// Page
// ─────────────────────────────────────────────────────────────────────────────

export function InstagramIntelPage() {
  const [tab, setTab] = useState<Tab>("discover");

  // Cross-tab state — selected niche + brand + post propagate between tabs
  const [niche, setNiche]           = useState<string>("");
  const [brand, setBrand]           = useState<string>("");
  const [selectedPost, setSelectedPost] = useState<ScrapedPost | null>(null);

  // Mutations
  const discover = useDiscoverBrands();
  const topViral = useTopViralPosts();
  const similar  = useSimilarPosts();
  const generate = useGenerateContent();

  // Auto-advance: when discover returns brands, stay on discover so the user
  // picks one.  When user picks a brand, jump to viral tab.
  const handlePickBrand = (username: string) => {
    setBrand(username);
    topViral.mutate({ username, niche, top_n: 10, post_limit: 18 });
    setTab("viral");
  };

  const handleRunDiscover = () => {
    if (!niche.trim()) return;
    discover.mutate({ niche: niche.trim(), limit: 10 });
  };

  const handlePickPostForSimilar = (
    post: ScrapedPost,
    mode: "caption" | "visual"
  ) => {
    setSelectedPost(post);
    similar.mutate({
      query_text: mode === "caption" ? post.caption : undefined,
      viral_post_id: undefined,             // no id yet — query by text directly
      mode,
      limit: 10,
      threshold: 0.55,
    });
    setTab("similar");
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Instagram Intelligence"
        description="Connected AI pipeline — discover, analyse, recreate"
      />

      {/* Tab bar */}
      <div className="flex gap-1 rounded-md border border-border bg-card p-1">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={cn(
              "flex flex-1 items-center justify-center gap-1.5 rounded px-3 py-2 text-sm font-medium transition-colors",
              tab === t.id
                ? "bg-primary/15 text-primary"
                : "text-muted-foreground hover:text-foreground"
            )}
          >
            <t.icon className="h-4 w-4" />
            {t.label}
          </button>
        ))}
      </div>

      {/* ── Discover ─────────────────────────────────────────────────── */}
      {tab === "discover" && (
        <DiscoverTab
          niche={niche}
          setNiche={setNiche}
          loading={discover.isPending}
          brands={discover.data?.brands ?? []}
          onRun={handleRunDiscover}
          onPickBrand={handlePickBrand}
        />
      )}

      {/* ── Top Viral ─────────────────────────────────────────────────── */}
      {tab === "viral" && (
        <ViralTab
          username={brand}
          setUsername={setBrand}
          niche={niche}
          setNiche={setNiche}
          loading={topViral.isPending}
          posts={topViral.data?.top_viral_posts ?? []}
          followers={topViral.data?.followers ?? 0}
          onSearch={(u, n) =>
            topViral.mutate({ username: u, niche: n, top_n: 10, post_limit: 18 })
          }
          onPickPostForSimilar={handlePickPostForSimilar}
        />
      )}

      {/* ── Similar Posts ─────────────────────────────────────────────── */}
      {tab === "similar" && (
        <SimilarTab
          source={selectedPost}
          loading={similar.isPending}
          matches={similar.data?.matches ?? []}
          mode={similar.data?.mode ?? "caption"}
        />
      )}

      {/* ── Generate Content ──────────────────────────────────────────── */}
      {tab === "generate" && (
        <GenerateTab
          niche={niche}
          setNiche={setNiche}
          loading={generate.isPending}
          brief={generate.data?.generated_brief ?? ""}
          provider={generate.data?.provider ?? null}
          inspirationCount={generate.data?.inspiration_count ?? 0}
          warning={generate.data?.warning}
          onGenerate={(payload) => generate.mutate(payload)}
        />
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Tab — Discover
// ─────────────────────────────────────────────────────────────────────────────

function DiscoverTab(props: {
  niche: string;
  setNiche: (v: string) => void;
  loading: boolean;
  brands: DiscoveredBrand[];
  onRun: () => void;
  onPickBrand: (username: string) => void;
}) {
  const { niche, setNiche, loading, brands, onRun, onPickBrand } = props;

  return (
    <div className="space-y-4">
      <Card>
        <CardContent className="p-4 space-y-3">
          <div className="flex gap-2">
            <Input
              placeholder="Enter a niche (e.g. 'Hijab Fashion', 'Sportswear')"
              value={niche}
              onChange={(e) => setNiche(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && onRun()}
            />
            <Button onClick={onRun} disabled={!niche.trim() || loading} className="gap-1.5">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
              Discover
            </Button>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {NICHE_PRESETS.map((preset) => (
              <button
                key={preset}
                onClick={() => {
                  setNiche(preset);
                }}
                disabled={loading}
                className="rounded-full border border-border px-3 py-1 text-xs text-muted-foreground hover:border-primary/40 hover:text-primary"
              >
                {preset}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {brands.length === 0 && !loading && (
        <EmptyState
          title="No brands yet"
          description="Enter a niche and tap Discover to find the top accounts."
        />
      )}

      {brands.length > 0 && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {brands.map((b, i) => (
            <Card key={b.username} className="hover:border-primary/40 transition-colors">
              <CardContent className="p-4 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-muted-foreground">#{i + 1}</span>
                      <p className="truncate text-sm font-semibold">@{b.username}</p>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {formatNumber(b.followers)} followers
                    </p>
                  </div>
                  <Badge variant="outline" className="shrink-0">
                    {b.rank_score.toFixed(0)}
                  </Badge>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs">
                  <Metric label="avg likes"   value={formatNumber(b.avg_likes)} />
                  <Metric label="engagement"  value={formatNumber(b.total_engagement)} />
                  <Metric label="posts seen"  value={String(b.post_count)} />
                  <Metric label="hashtags"    value={String(b.hashtag_sources.length)} />
                </div>

                <Button
                  size="sm"
                  variant="secondary"
                  className="w-full"
                  onClick={() => onPickBrand(b.username)}
                >
                  Analyze top viral →
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Tab — Top Viral
// ─────────────────────────────────────────────────────────────────────────────

function ViralTab(props: {
  username: string;
  setUsername: (v: string) => void;
  niche: string;
  setNiche: (v: string) => void;
  loading: boolean;
  posts: ScrapedPost[];
  followers: number;
  onSearch: (username: string, niche: string) => void;
  onPickPostForSimilar: (p: ScrapedPost, mode: "caption" | "visual") => void;
}) {
  const { username, setUsername, niche, setNiche, loading, posts, followers, onSearch, onPickPostForSimilar } = props;

  return (
    <div className="space-y-4">
      <Card>
        <CardContent className="p-4 space-y-3">
          <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
            <div className="space-y-1 md:col-span-2">
              <Label className="text-xs">Username</Label>
              <Input
                placeholder="brand username (no @)"
                value={username}
                onChange={(e) => setUsername(e.target.value.replace(/^@/, ""))}
              />
            </div>
            <div className="space-y-1">
              <Label className="text-xs">Niche</Label>
              <Input
                placeholder="optional"
                value={niche}
                onChange={(e) => setNiche(e.target.value)}
              />
            </div>
          </div>
          <Button
            onClick={() => onSearch(username, niche)}
            disabled={!username.trim() || loading}
            className="w-full gap-1.5"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Flame className="h-4 w-4" />}
            Fetch top viral posts
          </Button>
          {followers > 0 && (
            <p className="text-xs text-muted-foreground">
              @{username} • {formatNumber(followers)} followers
            </p>
          )}
        </CardContent>
      </Card>

      {posts.length === 0 && !loading && (
        <EmptyState
          title="No posts loaded"
          description="Pick a brand from Discover or enter one above."
        />
      )}

      {posts.length > 0 && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {posts.map((p, i) => (
            <ViralPostCard
              key={p.shortcode || p.post_id || i}
              rank={i + 1}
              post={p}
              onSimilarCaption={() => onPickPostForSimilar(p, "caption")}
              onSimilarVisual={() => onPickPostForSimilar(p, "visual")}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function ViralPostCard(props: {
  rank: number;
  post: ScrapedPost;
  onSimilarCaption: () => void;
  onSimilarVisual: () => void;
}) {
  const { rank, post, onSimilarCaption, onSimilarVisual } = props;
  const caption = (post.caption || "").slice(0, 140);

  return (
    <Card className="overflow-hidden">
      {post.image_url && (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={post.image_url}
          alt={`@${post.username} post`}
          className="aspect-square w-full object-cover"
          loading="lazy"
        />
      )}
      <CardContent className="p-3 space-y-2.5">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <p className="text-xs text-muted-foreground">#{rank}</p>
            <p className="truncate text-sm font-semibold">@{post.username}</p>
          </div>
          {post.viral_score != null && (
            <Badge>{post.viral_score.toFixed(0)}</Badge>
          )}
        </div>

        {caption && (
          <p className="line-clamp-3 text-xs text-muted-foreground" dir="auto">
            {caption}
          </p>
        )}

        <div className="grid grid-cols-3 gap-2 text-[11px]">
          <Metric label="likes"     value={formatNumber(post.likes)} />
          <Metric label="comments"  value={formatNumber(post.comments_count)} />
          <Metric label="ER%"       value={
            post.engagement_rate != null ? post.engagement_rate.toFixed(2) : "—"
          } />
        </div>

        {post.hook_type && (
          <div className="flex flex-wrap gap-1">
            <Badge variant="outline" className="text-[10px]">
              hook: {post.hook_type}
            </Badge>
            {post.cta && (
              <Badge variant="outline" className="text-[10px]">
                cta: {post.cta}
              </Badge>
            )}
          </div>
        )}

        <div className="flex gap-1.5 pt-1">
          <Button
            size="sm"
            variant="secondary"
            className="flex-1 text-xs"
            onClick={onSimilarCaption}
          >
            Similar by caption
          </Button>
          <Button
            size="sm"
            variant="secondary"
            className="flex-1 text-xs"
            onClick={onSimilarVisual}
          >
            Similar by visual
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Tab — Similar Posts
// ─────────────────────────────────────────────────────────────────────────────

function SimilarTab(props: {
  source: ScrapedPost | null;
  loading: boolean;
  matches: SimilarPostMatch[];
  mode: "caption" | "visual";
}) {
  const { source, loading, matches, mode } = props;

  if (!source) {
    return (
      <EmptyState
        title="No reference selected"
        description="Pick a post in Top Viral and click 'Similar by caption' or 'Similar by visual'."
      />
    );
  }

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Source · @{source.username} · mode: {mode}
          </CardTitle>
        </CardHeader>
        <CardContent className="p-4 pt-0 space-y-2">
          <p className="line-clamp-2 text-sm text-muted-foreground" dir="auto">
            {source.caption}
          </p>
          {loading && (
            <p className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Running vector similarity search…
            </p>
          )}
        </CardContent>
      </Card>

      {matches.length === 0 && !loading && (
        <EmptyState
          title="No similar posts yet"
          description="Scrape more profiles to build the corpus, then try again."
        />
      )}

      {matches.length > 0 && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {matches.map((m) => (
            <Card key={m.id} className="overflow-hidden">
              {m.image_url && (
                <img
                  src={m.image_url}
                  alt={`@${m.username}`}
                  className="aspect-square w-full object-cover"
                  loading="lazy"
                />
              )}
              <CardContent className="p-3 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <p className="truncate text-sm font-semibold">@{m.username}</p>
                  <Badge variant="secondary">{(m.similarity * 100).toFixed(0)}%</Badge>
                </div>
                {m.caption && (
                  <p className="line-clamp-2 text-xs text-muted-foreground" dir="auto">
                    {m.caption}
                  </p>
                )}
                <div className="flex flex-wrap gap-1">
                  {m.hook_type && (
                    <Badge variant="outline" className="text-[10px]">
                      hook: {m.hook_type}
                    </Badge>
                  )}
                  {m.visual_style && (
                    <Badge variant="outline" className="text-[10px]">
                      visual: {m.visual_style}
                    </Badge>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Tab — Generate Content
// ─────────────────────────────────────────────────────────────────────────────

function GenerateTab(props: {
  niche: string;
  setNiche: (v: string) => void;
  loading: boolean;
  brief: string;
  provider: string | null;
  inspirationCount: number;
  warning?: string;
  onGenerate: (payload: {
    niche: string;
    intent?: "post" | "reel" | "carousel" | "story";
    hook_type?: string;
    inspiration_top_n?: number;
  }) => void;
}) {
  const { niche, setNiche, loading, brief, provider, inspirationCount, warning, onGenerate } = props;

  const [intent, setIntent]     = useState<"post" | "reel" | "carousel" | "story">("post");
  const [hookType, setHookType] = useState<string>("");

  const handle = () => {
    if (!niche.trim()) return;
    onGenerate({
      niche: niche.trim(),
      intent,
      hook_type: hookType || undefined,
      inspiration_top_n: 5,
    });
  };

  return (
    <div className="space-y-4">
      <Card>
        <CardContent className="p-4 space-y-3">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <div className="space-y-1 md:col-span-2">
              <Label className="text-xs">Niche</Label>
              <Input
                placeholder="e.g. Hijab Fashion"
                value={niche}
                onChange={(e) => setNiche(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label className="text-xs">Intent</Label>
              <Select value={intent} onValueChange={(v) => setIntent(v as typeof intent)}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="post">Post</SelectItem>
                  <SelectItem value="reel">Reel</SelectItem>
                  <SelectItem value="carousel">Carousel</SelectItem>
                  <SelectItem value="story">Story</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="space-y-1">
            <Label className="text-xs">Hook type (optional)</Label>
            <Select value={hookType} onValueChange={(v) => setHookType(v === "any" ? "" : v)}>
              <SelectTrigger>
                <SelectValue placeholder="any" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="any">any</SelectItem>
                {HOOK_TYPES.map((h) => (
                  <SelectItem key={h} value={h}>
                    {h}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <Button onClick={handle} disabled={!niche.trim() || loading} className="w-full gap-1.5">
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Generate content brief
          </Button>
        </CardContent>
      </Card>

      {warning && (
        <Card className="border-amber-500/40 bg-amber-500/5">
          <CardContent className="p-4 text-sm">{warning}</CardContent>
        </Card>
      )}

      {brief && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <CardTitle className="text-base">Generated brief</CardTitle>
              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                <span>inspiration: {inspirationCount} posts</span>
                {provider && <Badge variant="outline">{provider}</Badge>}
              </div>
            </div>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <pre
              className="whitespace-pre-wrap rounded-md border border-border bg-muted/30 p-3 text-sm leading-relaxed"
              dir="auto"
            >
              {brief}
            </pre>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Small inline metric component (shared across cards)
// ─────────────────────────────────────────────────────────────────────────────

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded border border-border bg-muted/20 px-2 py-1.5">
      <p className="text-[10px] uppercase tracking-wider text-muted-foreground">{label}</p>
      <p className="text-sm font-semibold">{value}</p>
    </div>
  );
}
