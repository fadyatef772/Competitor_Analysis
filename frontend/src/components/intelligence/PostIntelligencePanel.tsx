import { useState } from "react";
import { Brain, X, Zap } from "lucide-react";
import { HookTypeBadge } from "@/components/intelligence/HookTypeBadge";
import { PromptLabPanel } from "@/components/intelligence/PromptLabPanel";
import { ScoreRing } from "@/components/ui/score-ring";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { formatNumber } from "@/lib/utils";

export interface ViralPostDetail {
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
  category?: string;
}

interface PostIntelligencePanelProps {
  post: ViralPostDetail;
  onClose: () => void;
}

type PanelTab = "dna" | "prompts";

export function PostIntelligencePanel({ post, onClose }: PostIntelligencePanelProps) {
  const [tab, setTab] = useState<PanelTab>("dna");

  return (
    <div className="flex h-full flex-col overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div className="flex items-center gap-2">
          <Brain className="h-4 w-4 text-primary" />
          <span className="text-sm font-semibold text-foreground">Post Intelligence</span>
        </div>
        <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onClose}>
          <X className="h-4 w-4" />
        </Button>
      </div>

      {/* Post preview */}
      <div className="border-b border-border bg-muted/30 px-4 py-3">
        <div className="flex items-center gap-3">
          {/* Thumbnail */}
          <div className="relative h-14 w-14 shrink-0 overflow-hidden rounded-md bg-muted">
            {post.image_url ? (
              <img
                src={post.image_url}
                alt=""
                className="h-full w-full object-cover"
                onError={(e) => {
                  (e.target as HTMLImageElement).style.display = "none";
                }}
              />
            ) : (
              <div className="flex h-full w-full items-center justify-center text-muted-foreground">
                {post.is_video ? "🎬" : "📷"}
              </div>
            )}
            {post.is_video && (
              <div className="absolute bottom-0.5 right-0.5 rounded bg-black/60 px-1 text-[9px] text-white">
                REEL
              </div>
            )}
          </div>

          {/* Info */}
          <div className="min-w-0 flex-1">
            <p className="font-mono text-[11px] font-semibold text-foreground">@{post.username}</p>
            <p className="mt-0.5 line-clamp-2 text-[11px] leading-snug text-muted-foreground">
              {post.caption?.slice(0, 120)}
            </p>
          </div>

          {/* Score */}
          <ScoreRing score={post.viral_score} size={44} className="shrink-0" />
        </div>

        {/* Stats */}
        <div className="mt-2 flex gap-4 text-[11px] text-muted-foreground">
          <span>❤️ {formatNumber(post.likes)}</span>
          <span>💬 {formatNumber(post.comments_count)}</span>
          <span>⚡ {post.engagement_score?.toFixed(1)}% ER</span>
        </div>
      </div>

      {/* Tab bar */}
      <div className="flex border-b border-border">
        {(["dna", "prompts"] as PanelTab[]).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={cn(
              "flex-1 py-2 text-xs font-medium transition-colors",
              tab === t
                ? "border-b-2 border-primary text-primary"
                : "text-muted-foreground hover:text-foreground"
            )}
          >
            {t === "dna" ? "🧬 Content DNA" : "🔮 Prompt Lab"}
          </button>
        ))}
      </div>

      {/* Scrollable body */}
      <div className="flex-1 overflow-y-auto px-4 py-4">
        {tab === "dna" ? (
          <DnaTab post={post} />
        ) : (
          <PromptLabPanel post={post} />
        )}
      </div>
    </div>
  );
}

function DnaTab({ post }: { post: ViralPostDetail }) {
  return (
    <div className="space-y-4">
      {/* Hook type */}
      <div className="space-y-1.5">
        <p className="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
          Hook Type
        </p>
        <div className="flex items-center gap-2">
          <HookTypeBadge hookType={post.hook_type} />
          {post.hook_text && (
            <span className="line-clamp-1 text-xs text-muted-foreground">"{post.hook_text}"</span>
          )}
        </div>
      </div>

      {/* Why it worked */}
      {post.why_it_worked && (
        <div className="space-y-1.5">
          <p className="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
            Why It Worked
          </p>
          <p className="text-xs leading-relaxed text-foreground">{post.why_it_worked}</p>
        </div>
      )}

      {/* Emotional triggers */}
      {post.emotional_triggers?.length > 0 && (
        <div className="space-y-1.5">
          <p className="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
            Emotional Triggers
          </p>
          <div className="flex flex-wrap gap-1.5">
            {post.emotional_triggers.map((t) => (
              <span
                key={t}
                className="rounded-full bg-purple-intel/10 px-2 py-0.5 text-[11px] font-medium text-purple-intel"
              >
                {t}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Replication framework */}
      <div className="space-y-1.5 rounded-lg border border-primary/20 bg-primary/5 p-3">
        <p className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-widest text-primary">
          <Zap className="h-3 w-3" />
          Replication Blueprint
        </p>
        <p className="text-[11px] leading-relaxed text-muted-foreground">
          Use{" "}
          <span className="font-semibold text-foreground capitalize">
            {post.hook_type?.replace("_", " ")}
          </span>{" "}
          hook → demonstrate product value → close with single direct CTA. Mirror visual style with
          Egyptian Arabic caption.
        </p>
      </div>

      {/* Caption preview */}
      {post.caption && (
        <div className="space-y-1.5">
          <p className="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
            Original Caption
          </p>
          <div className="max-h-32 overflow-y-auto rounded-lg bg-muted/40 p-2.5">
            <p className="whitespace-pre-wrap text-[11px] leading-relaxed text-muted-foreground">
              {post.caption}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
