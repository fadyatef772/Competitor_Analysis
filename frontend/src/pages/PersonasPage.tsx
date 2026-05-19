import { useState } from "react";
import { Brain, Users } from "lucide-react";
import { EmptyState } from "@/components/common/EmptyState";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { usePersonas, useExtractPersona } from "@/hooks/useIntelligence";

type Persona = {
  id: string;
  persona_name: string;
  age_range: string;
  gender: string;
  archetype: string;
  motivations: string[];
  pain_points: string[];
  desires: string[];
  objections: string[];
  language_patterns: string[];
  buying_triggers: string[];
  dominant_sentiment: string;
  marketing_message: string;
  comment_sample_count: number;
  confidence_score: number;
  created_at: string;
};

export function PersonasPage() {
  const [username, setUsername] = useState("");
  const { data, isLoading } = usePersonas(50);
  const extractPersona = useExtractPersona();

  const personas: Persona[] = data?.personas ?? [];

  const handleExtract = () => {
    if (!username.trim()) return;
    extractPersona.mutate(username.trim().replace("@", ""));
    setUsername("");
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Audience Personas"
        description="AI-synthesized audience archetypes from competitor comment analysis"
      />

      {/* Extract form */}
      <Card>
        <CardContent className="p-4">
          <div className="flex gap-2">
            <Input
              placeholder="Enter competitor username (e.g. brandsofegypt)"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleExtract()}
              className="flex-1"
            />
            <Button
              onClick={handleExtract}
              disabled={!username.trim() || extractPersona.isPending}
              className="gap-1.5"
            >
              <Brain className="h-4 w-4" />
              {extractPersona.isPending ? "Extracting…" : "Extract Persona"}
            </Button>
          </div>
          <p className="mt-2 text-[11px] text-muted-foreground">
            Competitor must have been analyzed first. The persona extraction uses comment data + Claude AI.
          </p>
        </CardContent>
      </Card>

      {/* Personas grid */}
      {isLoading ? (
        <LoadingSpinner label="Loading personas…" />
      ) : personas.length === 0 ? (
        <EmptyState
          title="No personas yet"
          description="Enter a competitor username above to extract an audience persona from their comments."
          icon={<Users className="h-10 w-10 text-muted-foreground/30" />}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {personas.map((p) => (
            <PersonaCard key={p.id} persona={p} />
          ))}
        </div>
      )}
    </div>
  );
}

function PersonaCard({ persona }: { persona: Persona }) {
  const [expanded, setExpanded] = useState(false);
  const sentimentColor =
    persona.dominant_sentiment === "positive"
      ? "text-primary"
      : persona.dominant_sentiment === "negative"
      ? "text-destructive"
      : "text-muted-foreground";

  return (
    <Card className="transition-all hover:border-primary/30">
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between">
          <div>
            <CardTitle className="text-sm font-bold leading-snug">
              {persona.persona_name}
            </CardTitle>
            <div className="mt-1 flex items-center gap-2">
              {persona.age_range && (
                <span className="text-[11px] text-muted-foreground">{persona.age_range}</span>
              )}
              {persona.archetype && (
                <span className="rounded-full bg-accent px-2 py-0.5 text-[11px] capitalize text-muted-foreground">
                  {persona.archetype.replace(/-/g, " ")}
                </span>
              )}
            </div>
          </div>
          <div className="text-right">
            <div className="text-xs font-semibold text-primary">
              {(persona.confidence_score * 100).toFixed(0)}%
            </div>
            <div className="text-[10px] text-muted-foreground">confidence</div>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        {/* Marketing message */}
        {persona.marketing_message && (
          <div className="rounded-md bg-primary/10 border border-primary/20 px-3 py-2">
            <p className="text-[11px] font-semibold text-primary mb-0.5">Key Message</p>
            <p className="text-xs italic">&ldquo;{persona.marketing_message}&rdquo;</p>
          </div>
        )}

        {/* Motivations */}
        {persona.motivations?.length > 0 && (
          <PersonaSection
            label="Motivations"
            items={persona.motivations}
            color="text-primary"
          />
        )}

        {expanded && (
          <>
            {persona.pain_points?.length > 0 && (
              <PersonaSection label="Pain Points" items={persona.pain_points} color="text-destructive" />
            )}
            {persona.desires?.length > 0 && (
              <PersonaSection label="Desires" items={persona.desires} color="text-gold" />
            )}
            {persona.buying_triggers?.length > 0 && (
              <PersonaSection label="Buying Triggers" items={persona.buying_triggers} color="text-blue-intel" />
            )}
            {persona.language_patterns?.length > 0 && (
              <PersonaSection label="Language Patterns" items={persona.language_patterns} color="text-muted-foreground" />
            )}
          </>
        )}

        {/* Footer */}
        <div className="flex items-center justify-between pt-1">
          <div className="flex items-center gap-2 text-[10px] text-muted-foreground">
            <span>{persona.comment_sample_count} comments analyzed</span>
            <span className={sentimentColor}>● {persona.dominant_sentiment}</span>
          </div>
          <button
            onClick={() => setExpanded(!expanded)}
            className="text-[11px] text-primary hover:underline"
          >
            {expanded ? "Less ↑" : "More ↓"}
          </button>
        </div>
      </CardContent>
    </Card>
  );
}

function PersonaSection({
  label,
  items,
  color,
}: {
  label: string;
  items: string[];
  color: string;
}) {
  return (
    <div>
      <p className={`mb-1 text-[10px] font-semibold uppercase tracking-wider ${color}`}>
        {label}
      </p>
      <ul className="space-y-0.5">
        {items.slice(0, 3).map((item, i) => (
          <li key={i} className="flex items-start gap-1.5 text-xs text-foreground/80">
            <span className={`mt-0.5 shrink-0 ${color}`}>›</span>
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}
