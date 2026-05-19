import { useState } from "react";
import { Copy, Sparkles } from "lucide-react";
import { toast } from "sonner";

import { EmptyState } from "@/components/common/EmptyState";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { HookTypeBadge } from "@/components/intelligence/HookTypeBadge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useHooks, useHooksByType, useGenerateVariations } from "@/hooks/useIntelligence";

const HOOK_TYPES = [
  { value: "all", label: "All Types" },
  { value: "curiosity", label: "Curiosity" },
  { value: "emotional", label: "Emotional" },
  { value: "social_proof", label: "Social Proof" },
  { value: "storytelling", label: "Storytelling" },
  { value: "urgency", label: "Urgency" },
  { value: "exclusivity", label: "Exclusivity" },
  { value: "transformation", label: "Transformation" },
  { value: "question", label: "Question" },
  { value: "controversy", label: "Controversy" },
  { value: "direct", label: "Direct" },
];

type Hook = {
  id: string;
  hook_type: string;
  hook_text: string;
  hook_framework: string;
  emotional_intent: string;
  niche: string;
  avg_engagement_rate: number;
  virality_signal: number;
  times_seen: number;
  ai_variations: string[];
  username: string;
};

export function HookLibraryPage() {
  const [selectedType, setSelectedType] = useState("all");
  const [expandedHook, setExpandedHook] = useState<string | null>(null);

  const { data: hooksData, isLoading } = useHooks({
    hook_type: selectedType !== "all" ? selectedType : undefined,
  });
  const { data: byTypeData } = useHooksByType(3);
  const generateVariations = useGenerateVariations();

  const hooks: Hook[] = hooksData?.hooks ?? [];
  const hooksByType: Record<string, Hook[]> = byTypeData?.hooks_by_type ?? {};

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
    toast.success("Copied to clipboard");
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Hook Library"
        description="Extracted hook frameworks ranked by virality — your creative intelligence arsenal"
        actions={
          <Select
            value={selectedType}
            onValueChange={(v: string) => setSelectedType(v)}
          >
            <SelectTrigger className="w-44">
              <SelectValue placeholder="All Types" />
            </SelectTrigger>
            <SelectContent>
              {HOOK_TYPES.map((t) => (
                <SelectItem key={t.value} value={t.value}>
                  {t.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        }
      />

      {/* Browse by type (overview grid) — shown when no filter selected */}
      {selectedType === "all" && Object.keys(hooksByType).length > 0 && (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">
            By Hook Type
          </h3>
          <div className="grid gap-4 md:grid-cols-2">
            {Object.entries(hooksByType).map(([type, typeHooks]) => (
              <Card key={type}>
                <CardHeader className="flex flex-row items-center gap-2 pb-2">
                  <HookTypeBadge hookType={type} />
                  <span className="text-xs text-muted-foreground">{typeHooks.length} hooks</span>
                  <button
                    onClick={() => setSelectedType(type)}
                    className="ml-auto text-[11px] text-primary hover:underline"
                  >
                    View all →
                  </button>
                </CardHeader>
                <CardContent className="space-y-2">
                  {typeHooks.map((h) => (
                    <div
                      key={h.id}
                      className="rounded-md bg-accent/50 p-2 text-xs"
                    >
                      <p className="line-clamp-1 font-medium">
                        &ldquo;{h.hook_text}&rdquo;
                      </p>
                      <p className="text-[10px] text-muted-foreground">
                        @{h.username} · VS {h.virality_signal?.toFixed(1)}
                      </p>
                    </div>
                  ))}
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      {/* Full list */}
      {isLoading ? (
        <LoadingSpinner label="Loading hook library…" />
      ) : hooks.length === 0 ? (
        <EmptyState
          title="No hooks yet"
          description="Hooks are extracted automatically when you run scrape jobs or competitor analyses."
        />
      ) : (
        <div className="space-y-3">
          <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">
            {selectedType !== "all" ? `${selectedType.replace("_", " ")} hooks` : "All Hooks"} — {hooks.length}
          </h3>
          {hooks.map((hook) => (
            <HookCard
              key={hook.id}
              hook={hook}
              expanded={expandedHook === hook.id}
              onToggle={() =>
                setExpandedHook(expandedHook === hook.id ? null : hook.id)
              }
              onCopy={handleCopy}
              onGenerateVariations={() =>
                generateVariations.mutate({ hookId: hook.id, count: 5 })
              }
              isGenerating={generateVariations.isPending}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function HookCard({
  hook,
  expanded,
  onToggle,
  onCopy,
  onGenerateVariations,
  isGenerating,
}: {
  hook: Hook;
  expanded: boolean;
  onToggle: () => void;
  onCopy: (text: string) => void;
  onGenerateVariations: () => void;
  isGenerating: boolean;
}) {
  return (
    <Card className="transition-all hover:border-primary/30">
      <CardContent className="p-4">
        {/* Header row */}
        <div className="mb-2 flex items-start gap-3">
          <div className="flex-1">
            <div className="mb-1 flex items-center gap-2">
              <HookTypeBadge hookType={hook.hook_type} />
              {hook.niche && (
                <span className="rounded-full bg-accent px-2 py-0.5 text-[10px] text-muted-foreground">
                  {hook.niche}
                </span>
              )}
              {hook.virality_signal > 0 && (
                <span className="ml-auto text-xs font-semibold text-primary">
                  VS {hook.virality_signal.toFixed(1)}
                </span>
              )}
            </div>
            <p
              className="cursor-pointer text-sm font-medium leading-snug"
              onClick={onToggle}
            >
              &ldquo;{hook.hook_text}&rdquo;
            </p>
          </div>
          <Button
            size="icon"
            variant="ghost"
            className="h-7 w-7 shrink-0"
            onClick={() => onCopy(hook.hook_text)}
          >
            <Copy className="h-3.5 w-3.5" />
          </Button>
        </div>

        {/* Framework pill */}
        {hook.hook_framework && (
          <p className="mb-2 rounded-md bg-accent px-2 py-1 text-[11px] font-mono text-muted-foreground">
            {hook.hook_framework}
          </p>
        )}

        {/* Meta */}
        <div className="flex items-center gap-3 text-[11px] text-muted-foreground">
          {hook.username && <span>@{hook.username}</span>}
          {hook.avg_engagement_rate > 0 && (
            <span>ER {hook.avg_engagement_rate.toFixed(2)}%</span>
          )}
          {hook.times_seen > 1 && <span>{hook.times_seen}× seen</span>}
          {hook.emotional_intent && (
            <span className="capitalize">{hook.emotional_intent.replace(/_/g, " ")}</span>
          )}
        </div>

        {/* Expanded: AI Variations */}
        {expanded && (
          <div className="mt-3 border-t border-border pt-3">
            <div className="mb-2 flex items-center justify-between">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                AI Variations
              </p>
              <Button
                size="sm"
                variant="outline"
                className="h-6 gap-1 px-2 text-[11px]"
                onClick={onGenerateVariations}
                disabled={isGenerating}
              >
                <Sparkles className="h-3 w-3" />
                {isGenerating ? "Generating…" : "Generate"}
              </Button>
            </div>
            {hook.ai_variations?.length > 0 ? (
              <div className="space-y-1.5">
                {hook.ai_variations.map((v, i) => (
                  <div
                    key={i}
                    className="flex items-center gap-2 rounded-md bg-accent/50 px-2 py-1.5"
                  >
                    <span className="text-xs">{v}</span>
                    <button
                      onClick={() => onCopy(v)}
                      className="ml-auto shrink-0 text-muted-foreground hover:text-foreground"
                    >
                      <Copy className="h-3 w-3" />
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-[11px] text-muted-foreground">
                Click "Generate" to create AI-powered hook variations in Egyptian Arabic.
              </p>
            )}
          </div>
        )}

        {/* Expand toggle */}
        <button
          onClick={onToggle}
          className="mt-2 text-[11px] text-primary hover:underline"
        >
          {expanded ? "Show less ↑" : "See variations & details ↓"}
        </button>
      </CardContent>
    </Card>
  );
}
