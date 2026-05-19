import { ArrowLeft } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { BrandInsights } from "@/components/brands/BrandInsights";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useBrand, useBrandPosts } from "@/hooks/useBrands";
import { formatNumber, formatPercent } from "@/lib/utils";

export function BrandDetailPage() {
  const { username } = useParams<{ username: string }>();
  const { data: brand, isLoading } = useBrand(username);
  const { data: postsData } = useBrandPosts(username);

  if (isLoading) {
    return <LoadingSpinner label="Loading brand…" />;
  }
  if (!brand) {
    return <p className="text-muted-foreground">Brand not found.</p>;
  }

  const sentiment = "positive_pct" in brand.sentiment_summary
    ? brand.sentiment_summary
    : null;

  return (
    <div>
      <Button variant="ghost" size="sm" asChild className="mb-4">
        <Link to="/">
          <ArrowLeft className="h-4 w-4" />
          Back to dashboard
        </Link>
      </Button>

      <PageHeader
        title={`@${brand.username}`}
        description={brand.full_name ?? brand.biography ?? undefined}
        actions={
          <Badge variant={brand.is_egypt ? "success" : "secondary"}>
            Egypt score: {brand.egypt_score.toFixed(2)}
          </Badge>
        }
      />

      <div className="mb-6 grid gap-4 md:grid-cols-4">
        <MetricCard label="Score" value={brand.score.toFixed(1)} />
        <MetricCard label="Followers" value={formatNumber(brand.followers)} />
        <MetricCard
          label="Engagement rate"
          value={formatPercent(brand.avg_engagement_rate)}
        />
        <MetricCard
          label="Avg likes/post"
          value={formatNumber(brand.avg_likes_per_post)}
        />
      </div>

      {sentiment && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="text-base">Audience sentiment</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-3 gap-4 text-center">
              <SentimentBlock
                label="Positive"
                pct={sentiment.positive_pct}
                color="text-emerald-600"
              />
              <SentimentBlock
                label="Neutral"
                pct={sentiment.neutral_pct}
                color="text-amber-600"
              />
              <SentimentBlock
                label="Negative"
                pct={sentiment.negative_pct}
                color="text-rose-600"
              />
            </div>
          </CardContent>
        </Card>
      )}

      <h2 className="mb-3 text-lg font-semibold">Insights</h2>
      <BrandInsights insight={brand.insight} />

      {postsData && postsData.posts.length > 0 && (
        <Card className="mt-6">
          <CardHeader>
            <CardTitle className="text-base">Recent posts</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {postsData.posts.slice(0, 9).map((p) => (
                <div
                  key={p.id}
                  className="rounded-md border p-3 text-sm"
                >
                  <p className="line-clamp-2 text-xs text-muted-foreground">
                    {p.caption ?? "—"}
                  </p>
                  <div className="mt-2 flex justify-between text-xs">
                    <span>♥ {formatNumber(p.likes)}</span>
                    <span>💬 {formatNumber(p.comments_count)}</span>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <Card>
      <CardContent className="p-4">
        <p className="text-xs text-muted-foreground">{label}</p>
        <p className="mt-1 text-xl font-semibold">{value}</p>
      </CardContent>
    </Card>
  );
}

function SentimentBlock({
  label,
  pct,
  color,
}: {
  label: string;
  pct: number;
  color: string;
}) {
  return (
    <div>
      <p className={`text-2xl font-bold ${color}`}>{pct.toFixed(1)}%</p>
      <p className="text-xs text-muted-foreground">{label}</p>
    </div>
  );
}
