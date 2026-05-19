-- ============================================================================
-- reset_and_setup.sql
-- Run this in the Supabase SQL Editor to wipe and recreate all tables cleanly.
-- Safe to run multiple times (idempotent).
-- ============================================================================

-- 1. DROP everything in reverse-dependency order
-- (CASCADE on each table automatically drops its triggers and policies)
drop table if exists public.competitor_analyses  cascade;
drop table if exists public.comments            cascade;
drop table if exists public.posts               cascade;
drop table if exists public.brands              cascade;
drop table if exists public.scrape_cache        cascade;
drop table if exists public.scrape_jobs         cascade;
drop table if exists public.profiles            cascade;

drop function if exists public.handle_new_user() cascade;
drop function if exists public.set_updated_at()  cascade;

-- ============================================================================
-- 2. MIGRATION 001 — Core schema
-- ============================================================================

create extension if not exists "uuid-ossp";
create extension if not exists "pgcrypto";

create table if not exists public.profiles (
  id            uuid primary key references auth.users(id) on delete cascade,
  email         text not null,
  full_name     text,
  role          text not null default 'user' check (role in ('user', 'admin')),
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now()
);

create index if not exists idx_profiles_email on public.profiles(email);

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, email, full_name)
  values (new.id, new.email, coalesce(new.raw_user_meta_data->>'full_name', new.email));
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

create table if not exists public.scrape_jobs (
  id             uuid primary key default uuid_generate_v4(),
  user_id        uuid not null references public.profiles(id) on delete cascade,
  category       text not null check (category in ('men', 'women')),
  hashtags       text[] not null default '{}',
  status         text not null default 'pending'
                  check (status in ('pending', 'scraping_hashtags', 'ranking',
                                     'filtering', 'deep_scraping', 'analyzing',
                                     'completed', 'failed', 'cancelled')),
  progress       integer not null default 0 check (progress between 0 and 100),
  error_message  text,
  started_at     timestamptz,
  completed_at   timestamptz,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now()
);

create index if not exists idx_scrape_jobs_user    on public.scrape_jobs(user_id);
create index if not exists idx_scrape_jobs_status  on public.scrape_jobs(status);
create index if not exists idx_scrape_jobs_created on public.scrape_jobs(created_at desc);

create table if not exists public.brands (
  id                   uuid primary key default uuid_generate_v4(),
  user_id              uuid not null references public.profiles(id) on delete cascade,
  job_id               uuid references public.scrape_jobs(id) on delete cascade,
  username             text not null,
  full_name            text,
  biography            text,
  category             text not null check (category in ('men', 'women')),
  followers            integer default 0,
  following            integer default 0,
  post_count           integer default 0,
  profile_pic_url      text,
  is_private           boolean default false,
  is_business          boolean default false,
  score                numeric(5,2) not null default 0,
  rank                 integer,
  egypt_score          numeric(4,3) default 0,
  is_egypt             boolean default false,
  frequency            integer default 0,
  total_likes          integer default 0,
  total_comments       integer default 0,
  total_engagement     integer default 0,
  avg_engagement_rate  numeric(8,4) default 0,
  avg_likes_per_post   numeric(10,1) default 0,
  posting_frequency    numeric(6,2),
  best_posting_day     text,
  best_posting_hour    text,
  sentiment_summary    jsonb default '{}'::jsonb,
  image_analysis       jsonb default '{}'::jsonb,
  insight              jsonb default '{}'::jsonb,
  created_at           timestamptz not null default now(),
  updated_at           timestamptz not null default now(),
  unique (user_id, job_id, username)
);

create index if not exists idx_brands_user             on public.brands(user_id);
create index if not exists idx_brands_job              on public.brands(job_id);
create index if not exists idx_brands_category_score   on public.brands(category, score desc);
create index if not exists idx_brands_username         on public.brands(username);

create table if not exists public.posts (
  id              uuid primary key default uuid_generate_v4(),
  user_id         uuid not null references public.profiles(id) on delete cascade,
  brand_id        uuid not null references public.brands(id) on delete cascade,
  post_id         text not null,
  username        text not null,
  caption         text,
  likes           integer default 0,
  comments_count  integer default 0,
  image_url       text,
  is_video        boolean default false,
  location        text,
  posted_at       timestamptz,
  created_at      timestamptz not null default now(),
  unique (brand_id, post_id)
);

create index if not exists idx_posts_brand  on public.posts(brand_id);
create index if not exists idx_posts_user   on public.posts(user_id);
create index if not exists idx_posts_posted on public.posts(posted_at desc);

create table if not exists public.comments (
  id               uuid primary key default uuid_generate_v4(),
  user_id          uuid not null references public.profiles(id) on delete cascade,
  post_id          uuid not null references public.posts(id) on delete cascade,
  commenter        text,
  text             text,
  sentiment        text check (sentiment in ('positive', 'negative', 'neutral')),
  sentiment_score  numeric(4,3),
  language         text,
  commented_at     timestamptz,
  created_at       timestamptz not null default now()
);

create index if not exists idx_comments_post      on public.comments(post_id);
create index if not exists idx_comments_sentiment on public.comments(sentiment);

create table if not exists public.scrape_cache (
  cache_key   text primary key,
  data        jsonb not null,
  expires_at  timestamptz not null,
  created_at  timestamptz not null default now()
);

create index if not exists idx_scrape_cache_expires on public.scrape_cache(expires_at);

create or replace function public.set_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger trg_profiles_updated before update on public.profiles
  for each row execute function public.set_updated_at();
create trigger trg_scrape_jobs_updated before update on public.scrape_jobs
  for each row execute function public.set_updated_at();
create trigger trg_brands_updated before update on public.brands
  for each row execute function public.set_updated_at();

-- ============================================================================
-- 3. MIGRATION 002 — RLS policies
-- ============================================================================

alter table public.profiles      enable row level security;
alter table public.scrape_jobs   enable row level security;
alter table public.brands        enable row level security;
alter table public.posts         enable row level security;
alter table public.comments      enable row level security;
alter table public.scrape_cache  enable row level security;

drop policy if exists "profiles_select_own"  on public.profiles;
create policy "profiles_select_own"  on public.profiles for select using (auth.uid() = id);
drop policy if exists "profiles_update_own"  on public.profiles;
create policy "profiles_update_own"  on public.profiles for update using (auth.uid() = id) with check (auth.uid() = id);

drop policy if exists "scrape_jobs_select_own" on public.scrape_jobs;
create policy "scrape_jobs_select_own" on public.scrape_jobs for select using (auth.uid() = user_id);
drop policy if exists "scrape_jobs_insert_own" on public.scrape_jobs;
create policy "scrape_jobs_insert_own" on public.scrape_jobs for insert with check (auth.uid() = user_id);
drop policy if exists "scrape_jobs_update_own" on public.scrape_jobs;
create policy "scrape_jobs_update_own" on public.scrape_jobs for update using (auth.uid() = user_id);
drop policy if exists "scrape_jobs_delete_own" on public.scrape_jobs;
create policy "scrape_jobs_delete_own" on public.scrape_jobs for delete using (auth.uid() = user_id);

drop policy if exists "brands_select_own" on public.brands;
create policy "brands_select_own" on public.brands for select using (auth.uid() = user_id);
drop policy if exists "brands_insert_own" on public.brands;
create policy "brands_insert_own" on public.brands for insert with check (auth.uid() = user_id);
drop policy if exists "brands_update_own" on public.brands;
create policy "brands_update_own" on public.brands for update using (auth.uid() = user_id);
drop policy if exists "brands_delete_own" on public.brands;
create policy "brands_delete_own" on public.brands for delete using (auth.uid() = user_id);

drop policy if exists "posts_select_own" on public.posts;
create policy "posts_select_own" on public.posts for select using (auth.uid() = user_id);
drop policy if exists "posts_insert_own" on public.posts;
create policy "posts_insert_own" on public.posts for insert with check (auth.uid() = user_id);
drop policy if exists "posts_delete_own" on public.posts;
create policy "posts_delete_own" on public.posts for delete using (auth.uid() = user_id);

drop policy if exists "comments_select_own" on public.comments;
create policy "comments_select_own" on public.comments for select using (auth.uid() = user_id);
drop policy if exists "comments_insert_own" on public.comments;
create policy "comments_insert_own" on public.comments for insert with check (auth.uid() = user_id);

drop policy if exists "scrape_cache_no_public" on public.scrape_cache;
create policy "scrape_cache_no_public" on public.scrape_cache for all using (false);

-- ============================================================================
-- 4. MIGRATION 004 — Competitor analyses
-- ============================================================================

create table if not exists public.competitor_analyses (
  id                     uuid primary key default uuid_generate_v4(),
  user_id                uuid not null references public.profiles(id) on delete cascade,
  username               text not null,
  status                 text not null default 'pending'
                           check (status in ('pending','scraping','analyzing','completed','failed')),
  full_name              text,
  biography              text,
  followers              integer default 0,
  following              integer default 0,
  post_count             integer default 0,
  profile_pic_url        text,
  is_private             boolean default false,
  is_business            boolean default false,
  viral_score            numeric(5,2) default 0,
  engagement_score       numeric(5,2) default 0,
  avg_engagement_rate    numeric(8,4) default 0,
  avg_likes              numeric(10,1) default 0,
  avg_comments           numeric(6,1) default 0,
  posting_frequency_days numeric(6,2),
  best_posting_day       text,
  best_posting_hour      text,
  top_hashtags           jsonb default '[]'::jsonb,
  viral_posts            jsonb default '[]'::jsonb,
  content_dna            jsonb default '{}'::jsonb,
  ai_insights            jsonb default '{}'::jsonb,
  error_message          text,
  scraped_at             timestamptz,
  created_at             timestamptz not null default now(),
  updated_at             timestamptz not null default now(),
  unique (user_id, username)
);

create index if not exists idx_competitor_user     on public.competitor_analyses(user_id);
create index if not exists idx_competitor_status   on public.competitor_analyses(status);
create index if not exists idx_competitor_username on public.competitor_analyses(username);

create trigger trg_competitor_updated before update on public.competitor_analyses
  for each row execute function public.set_updated_at();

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
