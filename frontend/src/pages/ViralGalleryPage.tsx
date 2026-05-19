import { useState } from "react";
import { Bookmark, ExternalLink, Flame } from "lucide-react";

import { EmptyState } from "@/components/common/EmptyState";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { HookTypeBadge } from "@/components/intelligence/HookTypeBadge";
import { ScoreRing } from "@/components/ui/score-ring";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  useViralGallery,
  useHookDistribution,
  useCollections,
  useAddToCollection,
  useCreateCollection,
} from "@/hooks/useIntelligence";
import { formatNumber } from "@/lib/utils";

const SORT_OPTIONS = [
  { value: "viral_score", label: "Viral Score" },
  { value: "engagement_score", label: "Engagement" },
  { value: "likes", label: "Likes" },
  { value: "comments_count", label: "Comments" },
  { value: "posted_at", label: "Most Recent" },
];

const HOOK_TYPES = [
  "curiosity", "emotional", "social_proof", "storytelling",
  "urgency", "exclusivity", "transformation", "question", "controversy", "direct",
];

type ViralPost = {
  id: string;
  post_id: string;
  username: string;
  caption: string;
  image_url: string;
  is_video: boolean;
  likes: number;
  comments_count: number;
  viral_score: number;
  engagement_score: number;
  hook_type: string;
  hook_text: string;
  why_it_worked: string;
  emotional_triggers: string[];
  posted_at: string;
  category: string;
};

export function ViralGalleryPage() {
  const [sortBy, setSortBy] = useState("viral_score");
  const [hookFilter, setHookFilter] = useState<string>("all");
  const [selectedPost, setSelectedPost] = useState<ViralPost | null>(null);

  const { data, isLoading } = useViralGallery({
    sort_by: sortBy,
    hook_type: hookFilter !== "all" ? hookFilter : undefined,
    limit: 30,
  });
  const { data: distData } = useHookDistribution();

  const posts: ViralPost[] = data?.posts ?? [];
  const distribution: { hook_type: string; count: number }[] = distData?.distribution ?? [];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Viral Gallery"
        description="Top performing posts ranked by viral intelligence scores"
        actions={
          <div className="flex gap-2">
            <Select value={sortBy} onValueChange={(v: string) => setSortBy(v)}>
              <SelectTrigger className="w-40">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {SORT_OPTIONS.map((o) => (
                  <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={hookFilter} onValueChange={(v: string) => setHookFilter(v)}>
              <SelectTrigger className="w-40">
                <SelectValue placeholder="All hooks" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All hooks</SelectItem>
                {HOOK_TYPES.map((h) => (
                  <SelectItem key={h} value={h} className="capitalize">
                    {h.replace("_", " ")}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        }
      />

      {/* Hook distribution pills */}
      {distribution.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {distribution.slice(0, 8).map((d) => (
            <button
              key={d.hook_type}
              onClick={() => setHookFilter(hookFilter === d.hook_type ? "all" : d.hook_type)}
              className="flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs transition-colors hover:border-primary/40"
              style={{
                borderColor: hookFilter === d.hook_type ? "hsl(142 70% 45% / 0.5)" : undefined,
                background: hookFilter === d.hook_type ? "hsl(142 70% 45% / 0.1)" : undefined,
              }}
            >
              <HookTypeBadge hookType={d.hook_type} />
              <span className="text-muted-foreground">{d.count}</span>
            </button>
          ))}
        </div>
      )}

      {isLoading ? (
        <LoadingSpinner label="Loading viral posts…" />
      ) : posts.length === 0 ? (
        <EmptyState
          title="No viral posts yet"
          description="Run a scrape job to start collecting and ranking viral content."
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {posts.map((post) => (
            <ViralPostCard
              key={post.id}
              post={post}
              onClick={() => setSelectedPost(post)}
            />
          ))}
        </div>
      )}

      {/* Post detail panel */}
      {selectedPost && (
        <PostDetailPanel
          post={selectedPost}
          onClose={() => setSelectedPost(null)}
        />
      )}
    </div>
  );
}

function ViralPostCard({
  post,
  onClick,
}: {
  post: ViralPost;
  onClick: () => void;
}) {
  return (
    <Card
      className="group cursor-pointer transition-all hover:border-primary/40"
      onClick={onClick}
    >
      {/* Thumbnail */}
      <div className="relative aspect-square overflow-hidden rounded-t-lg bg-accent">
        {post.image_url ? (
          <img
            src={post.image_url}
            alt={post.username}
            className="h-full w-full object-cover transition-transform group-hover:scale-105"
            loading="lazy"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center">
            <Flame className="h-12 w-12 text-muted-foreground/30" />
          </div>
        )}
        {/* Video badge */}
        {post.is_video && (
          <span className="absolute left-2 top-2 rounded-full bg-black/60 px-2 py-0.5 text-[10px] font-medium text-white">
            REEL
          </span>
        )}
        {/* Viral score overlay */}
        <div className="absolute right-2 top-2">
          <ScoreRing score={post.viral_score} size={44} strokeWidth={4} color="green" />
        </div>
      </div>

      <CardContent className="p-3">
        {/* Username + hook */}
        <div className="mb-2 flex items-center justify-between">
          <span className="text-xs font-semibold text-primary">@{post.username}</span>
          {post.hook_type && <HookTypeBadge hookType={post.hook_type} />}
        </div>

        {/* Hook text */}
        {post.hook_text && (
          <p className="mb-2 line-clamp-2 text-xs text-foreground/90">
            &ldquo;{post.hook_text}&rdquo;
          </p>
        )}

        {/* Metrics */}
        <div className="flex items-center gap-3 text-[11px] text-muted-foreground">
          <span>❤️ {formatNumber(post.likes)}</span>
          <span>💬 {formatNumber(post.comments_count)}</span>
          <span className="ml-auto text-primary">{post.viral_score?.toFixed(1)} VS</span>
        </div>
      </CardContent>
    </Card>
  );
}

function PostDetailPanel({
  post,
  onClose,
}: {
  post: ViralPost;
  onClose: () => void;
}) {
  const [showCollectionPicker, setShowCollectionPicker] = useState(false);
  const { data: collData } = useCollections();
  const collections: { id: string; name: string; color: string }[] = collData?.collections ?? [];
  const addToCollection = useAddToCollection();
  const createCollection = useCreateCollection();

  const handleSave = async (collectionId: string) => {
    addToCollection.mutate({
      collectionId,
      item: {
        item_type: "viral_post",
        viral_post_id: post.id,
        item_preview: {
          username: post.username,
          hook_text: post.hook_text,
          viral_score: post.viral_score,
          image_url: post.image_url,
        },
      },
    });
    setShowCollectionPicker(false);
  };

  const handleCreateAndSave = async () => {
    const result = await createCollection.mutateAsync({
      name: `${post.username} saves`,
      color: "#22c55e",
    });
    if (result?.id) handleSave(result.id);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-end" onClick={onClose}>
      <div
        className="relative h-full w-full max-w-lg overflow-y-auto border-l border-border bg-card p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          className="absolute right-4 top-4 text-muted-foreground hover:text-foreground"
        >
          ✕
        </button>

        <div className="mb-4">
          <div className="flex items-center gap-2">
            <h2 className="font-semibold">@{post.username}</h2>
            {post.hook_type && <HookTypeBadge hookType={post.hook_type} />}
          </div>
          <p className="text-xs text-muted-foreground">{post.posted_at?.slice(0, 10)}</p>
        </div>

        {/* Scores */}
        <div className="mb-4 flex gap-4">
          <ScoreRing score={post.viral_score} size={64} strokeWidth={5} label="Viral" color="green" />
          <ScoreRing score={post.engagement_score} size={64} strokeWidth={5} label="Engagement" color="blue" />
        </div>

        {/* Why it worked */}
        {post.why_it_worked && (
          <div className="mb-4 rounded-lg bg-primary/10 border border-primary/20 p-3">
            <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-primary">
              Why It Worked
            </p>
            <p className="text-sm text-foreground">{post.why_it_worked}</p>
          </div>
        )}

        {/* Hook text */}
        {post.hook_text && (
          <div className="mb-4">
            <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
              Opening Hook
            </p>
            <p className="rounded-md bg-accent p-2 text-sm italic">
              &ldquo;{post.hook_text}&rdquo;
            </p>
          </div>
        )}

        {/* Emotional triggers */}
        {post.emotional_triggers && post.emotional_triggers.length > 0 && (
          <div className="mb-4">
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
              Emotional Triggers
            </p>
            <div className="flex flex-wrap gap-1">
              {(Array.isArray(post.emotional_triggers) ? post.emotional_triggers : []).map(
                (trigger: string, i: number) => (
                  <span
                    key={i}
                    className="rounded-full bg-purple-intel/10 px-2 py-0.5 text-[11px] text-purple-intel border border-purple-intel/20"
                  >
                    {trigger.replace(/_/g, " ")}
                  </span>
                )
              )}
            </div>
          </div>
        )}

        {/* Caption */}
        {post.caption && (
          <div className="mb-4">
            <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
              Caption
            </p>
            <p className="whitespace-pre-wrap text-xs text-muted-foreground line-clamp-6">
              {post.caption}
            </p>
          </div>
        )}

        {/* Stats */}
        <div className="grid grid-cols-2 gap-2 rounded-lg bg-accent p-3 text-xs">
          <div>
            <p className="text-muted-foreground">Likes</p>
            <p className="font-semibold">{formatNumber(post.likes)}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Comments</p>
            <p className="font-semibold">{formatNumber(post.comments_count)}</p>
          </div>
        </div>

        {/* Actions */}
        <div className="mt-4 flex gap-2">
          <div className="relative flex-1">
            <Button
              size="sm"
              variant="outline"
              className="w-full gap-1.5"
              onClick={() => setShowCollectionPicker(!showCollectionPicker)}
              disabled={addToCollection.isPending}
            >
              <Bookmark className="h-3.5 w-3.5" />
              {addToCollection.isPending ? "Saving…" : "Save to Collection"}
            </Button>

            {/* Collection picker dropdown */}
            {showCollectionPicker && (
              <div className="absolute bottom-full mb-1 left-0 w-full z-10 rounded-lg border border-border bg-card shadow-xl p-2 space-y-1">
                {collections.length === 0 ? (
                  <button
                    onClick={handleCreateAndSave}
                    className="w-full rounded-md px-3 py-2 text-left text-xs text-primary hover:bg-accent"
                  >
                    + Create collection &amp; save
                  </button>
                ) : (
                  <>
                    {collections.slice(0, 6).map((c) => (
                      <button
                        key={c.id}
                        onClick={() => handleSave(c.id)}
                        className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-left text-xs hover:bg-accent"
                      >
                        <span
                          className="h-2.5 w-2.5 rounded-full shrink-0"
                          style={{ background: c.color || "#6366f1" }}
                        />
                        {c.name}
                      </button>
                    ))}
                    <button
                      onClick={handleCreateAndSave}
                      className="w-full rounded-md px-3 py-2 text-left text-xs text-primary hover:bg-accent border-t border-border mt-1 pt-2"
                    >
                      + New collection
                    </button>
                  </>
                )}
              </div>
            )}
          </div>

          {post.post_id && (
            <Button size="sm" variant="outline" className="gap-1.5" asChild>
              <a
                href={`https://instagram.com/p/${post.post_id}`}
                target="_blank"
                rel="noopener noreferrer"
              >
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
