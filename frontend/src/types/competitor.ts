export type AnalysisStatus = "pending" | "scraping" | "analyzing" | "completed" | "failed";

export interface HashtagEntry {
  tag: string;
  count: number;
}

export interface ViralPost {
  post_id: string;
  caption: string;
  likes: number;
  comments_count: number;
  engagement_rate: number;
  timestamp: string | null;
  image_url: string | null;
  is_video: boolean;
}

export interface ContentDNA {
  avg_caption_length: number;
  emoji_usage_pct: number;
  arabic_content_pct: number;
  cta_usage_pct: number;
  avg_hashtags_per_post: number;
  primary_tone: "promotional" | "inspirational" | "lifestyle" | "engagement";
  signals: {
    bilingual: boolean;
    emoji_heavy: boolean;
    cta_driven: boolean;
    hashtag_heavy: boolean;
  };
  viral_patterns: {
    uses_emojis: boolean;
    uses_arabic: boolean;
    uses_questions: boolean;
    uses_cta: boolean;
    avg_caption_length: number;
  };
  sentiment?: Record<string, unknown>;
}

export interface AIInsights {
  why_successful: string;
  strengths: string[];
  weaknesses: string[];
  opportunities: string[];
  best_posting_time: { day: string | null; hour: string | null };
  ai_summary?: string;
  engagement_benchmark?: {
    avg_er: number;
    viral_score: number;
    engagement_score: number;
  };
}

export interface CompetitorAnalysis {
  id: string;
  user_id: string;
  username: string;
  status: AnalysisStatus;
  full_name: string | null;
  biography: string | null;
  followers: number;
  following: number;
  post_count: number;
  profile_pic_url: string | null;
  is_private: boolean;
  is_business: boolean;
  viral_score: number;
  engagement_score: number;
  avg_engagement_rate: number;
  avg_likes: number;
  avg_comments: number;
  posting_frequency_days: number | null;
  best_posting_day: string | null;
  best_posting_hour: string | null;
  top_hashtags: HashtagEntry[];
  viral_posts: ViralPost[];
  content_dna: ContentDNA;
  ai_insights: AIInsights;
  error_message: string | null;
  scraped_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CompetitorListResponse {
  analyses: CompetitorAnalysis[];
  total: number;
}
