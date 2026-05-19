-- ============================================================================
-- 004_competitor_analysis.sql
-- Direct competitor profile analysis — user enters any Instagram username
-- and gets a full AI-powered breakdown.
-- ============================================================================

create table if not exists public.competitor_analyses (
  id                    uuid primary key default uuid_generate_v4(),
  user_id               uuid not null references public.profiles(id) on delete cascade,
  username              text not null,
  status                text not null default 'pending'
                          check (status in ('pending','scraping','analyzing','completed','failed')),
  -- Profile snapshot
  full_name             text,
  biography             text,
  followers             integer default 0,
  following             integer default 0,
  post_count            integer default 0,
  profile_pic_url       text,
  is_private            boolean default false,
  is_business           boolean default false,
  -- Core metrics
  viral_score           numeric(5,2) default 0,
  engagement_score      numeric(5,2) default 0,
  avg_engagement_rate   numeric(8,4) default 0,
  avg_likes             numeric(10,1) default 0,
  avg_comments          numeric(6,1) default 0,
  -- Posting patterns
  posting_frequency_days numeric(6,2),
  best_posting_day      text,
  best_posting_hour     text,
  -- Rich analysis blobs
  top_hashtags          jsonb default '[]'::jsonb,
  viral_posts           jsonb default '[]'::jsonb,
  content_dna           jsonb default '{}'::jsonb,
  ai_insights           jsonb default '{}'::jsonb,
  -- Meta
  error_message         text,
  scraped_at            timestamptz,
  created_at            timestamptz not null default now(),
  updated_at            timestamptz not null default now(),
  unique (user_id, username)
);

create index if not exists idx_competitor_user on public.competitor_analyses(user_id);
create index if not exists idx_competitor_status on public.competitor_analyses(status);
create index if not exists idx_competitor_username on public.competitor_analyses(username);

drop trigger if exists trg_competitor_updated on public.competitor_analyses;
create trigger trg_competitor_updated before update on public.competitor_analyses
  for each row execute function public.set_updated_at();

-- RLS
alter table public.competitor_analyses enable row level security;

drop policy if exists "competitor_select_own" on public.competitor_analyses;
create policy "competitor_select_own" on public.competitor_analyses
  for select using (auth.uid() = user_id);

drop policy if exists "competitor_insert_own" on public.competitor_analyses;
create policy "competitor_insert_own" on public.competitor_analyses
  for insert with check (auth.uid() = user_id);

drop policy if exists "competitor_update_own" on public.competitor_analyses;
create policy "competitor_update_own" on public.competitor_analyses
  for update using (auth.uid() = user_id);

drop policy if exists "competitor_delete_own" on public.competitor_analyses;
create policy "competitor_delete_own" on public.competitor_analyses
  for delete using (auth.uid() = user_id);
