import { useState } from "react";
import { Copy, Loader2, Sparkles, Wand2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useGeneratePrompts } from "@/hooks/useIntelligence";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

interface ViralPost {
  caption: string;
  hook_type: string;
  hook_text: string;
  emotional_triggers: string[];
  why_it_worked: string;
  username: string;
  viral_score: number;
  category?: string;
}

interface PromptLabPanelProps {
  post: ViralPost;
}

type PromptKey = "image_prompt" | "caption_prompt" | "recreation_prompt" | "campaign_prompt";

const PROMPT_TABS: { key: PromptKey; label: string; icon: string; description: string }[] = [
  { key: "image_prompt", label: "Image", icon: "🎨", description: "Midjourney / DALL-E direction" },
  { key: "caption_prompt", label: "Caption", icon: "✍️", description: "Arabic caption ready to post" },
  { key: "recreation_prompt", label: "Recreate", icon: "🎬", description: "Step-by-step production guide" },
  { key: "campaign_prompt", label: "Campaign", icon: "🚀", description: "3-post campaign brief" },
];

function copyToClipboard(text: string, label: string) {
  navigator.clipboard.writeText(text).then(() => toast.success(`${label} copied`));
}

export function PromptLabPanel({ post }: PromptLabPanelProps) {
  const [activeTab, setActiveTab] = useState<PromptKey>("image_prompt");
  const generate = useGeneratePrompts();

  const prompts = generate.data as Record<PromptKey, string> | undefined;

  const handleGenerate = () => {
    generate.mutate({
      caption: post.caption,
      hook_type: post.hook_type,
      hook_text: post.hook_text,
      emotional_triggers: post.emotional_triggers,
      why_it_worked: post.why_it_worked,
      username: post.username,
      niche: post.category ?? "fashion",
      viral_score: post.viral_score,
    });
  };

  return (
    <div className="space-y-4">
      {/* Generate button */}
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-foreground">AI Prompt Lab</p>
          <p className="text-xs text-muted-foreground">Generate production-ready prompts from this post's DNA</p>
        </div>
        <Button
          size="sm"
          onClick={handleGenerate}
          disabled={generate.isPending}
          className="gap-1.5"
        >
          {generate.isPending ? (
            <>
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Generating…
            </>
          ) : (
            <>
              <Wand2 className="h-3.5 w-3.5" />
              {prompts ? "Regenerate" : "Generate"}
            </>
          )}
        </Button>
      </div>

      {/* Empty state */}
      {!prompts && !generate.isPending && (
        <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed border-border py-10">
          <Sparkles className="h-8 w-8 text-muted-foreground/40" />
          <div className="text-center">
            <p className="text-sm font-medium text-muted-foreground">No prompts yet</p>
            <p className="text-xs text-muted-foreground/60">Click Generate to create AI prompts for this post</p>
          </div>
        </div>
      )}

      {/* Loading */}
      {generate.isPending && (
        <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed border-primary/30 py-10">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <p className="text-sm text-muted-foreground">AI is crafting your prompts…</p>
        </div>
      )}

      {/* Prompt tabs */}
      {prompts && !generate.isPending && (
        <div className="space-y-3">
          {/* Tab bar */}
          <div className="flex gap-1 rounded-lg bg-muted/50 p-1">
            {PROMPT_TABS.map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={cn(
                  "flex flex-1 items-center justify-center gap-1 rounded-md px-2 py-1.5 text-[11px] font-medium transition-all",
                  activeTab === tab.key
                    ? "bg-card text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                )}
              >
                <span>{tab.icon}</span>
                <span className="hidden sm:inline">{tab.label}</span>
              </button>
            ))}
          </div>

          {/* Active prompt content */}
          {PROMPT_TABS.filter((t) => t.key === activeTab).map((tab) => (
            <div key={tab.key} className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[11px] text-muted-foreground">{tab.description}</span>
                <button
                  onClick={() => copyToClipboard(prompts[tab.key] ?? "", tab.label)}
                  className="flex items-center gap-1 rounded-md px-2 py-1 text-[11px] text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                >
                  <Copy className="h-3 w-3" />
                  Copy
                </button>
              </div>
              <div className="max-h-48 overflow-y-auto rounded-lg border border-border bg-muted/30 p-3">
                <p className="whitespace-pre-wrap text-xs leading-relaxed text-foreground">
                  {prompts[tab.key]}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
