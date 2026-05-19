import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { BrandInsight } from "@/types/brand";

interface Props {
  insight: BrandInsight | Record<string, never>;
}

export function BrandInsights({ insight }: Props) {
  if (!("why_successful" in insight)) {
    return (
      <p className="text-sm text-muted-foreground">
        No insights generated yet.
      </p>
    );
  }

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Why successful</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm leading-relaxed">{insight.why_successful}</p>
          {insight.ai_summary && (
            <div className="mt-3 border-l-2 border-primary pl-3 text-sm italic text-muted-foreground">
              {insight.ai_summary}
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Strengths</CardTitle>
        </CardHeader>
        <CardContent>
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {insight.strengths.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Weaknesses</CardTitle>
        </CardHeader>
        <CardContent>
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {insight.weaknesses.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Opportunities</CardTitle>
        </CardHeader>
        <CardContent>
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {insight.opportunities.map((o, i) => (
              <li key={i}>{o}</li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
