export interface SentimentSummary {
  total_comments: number;
  positive: number;
  negative: number;
  neutral: number;
  positive_pct: number;
  negative_pct: number;
  neutral_pct: number;
  dominant_sentiment: "positive" | "negative" | "neutral";
}

export interface BrandInsight {
  why_successful: string;
  strengths: string[];
  weaknesses: string[];
  opportunities: string[];
  best_posting_time: { day: string | null; hour: string | null };
  ai_summary?: string;
}

export interface Brand {
  id: string;
  username: string;
  full_name?: string | null;
  biography?: string | null;
  category: "men" | "women";
  followers: number;
  score: number;
  rank?: number | null;
  egypt_score: number;
  is_egypt: boolean;
  frequency: number;
  total_likes: number;
  total_comments: number;
  total_engagement: number;
  avg_engagement_rate: number;
  avg_likes_per_post: number;
  posting_frequency?: number | null;
  best_posting_day?: string | null;
  best_posting_hour?: string | null;
  profile_pic_url?: string | null;
  sentiment_summary: SentimentSummary | Record<string, never>;
  image_analysis: Record<string, unknown>;
  insight: BrandInsight | Record<string, never>;
  created_at: string;
}

export interface TopBrandsResponse {
  category: string;
  brands: Brand[];
  job_id?: string | null;
}

export interface MarketOverview {
  category: string;
  brands_analyzed: number;
  avg_engagement_rate: number;
  top_brand?: string | null;
  top_score?: number | null;
}

export interface Post {
  id: string;
  post_id: string;
  username: string;
  caption?: string | null;
  likes: number;
  comments_count: number;
  image_url?: string | null;
  is_video: boolean;
  posted_at?: string | null;
}
