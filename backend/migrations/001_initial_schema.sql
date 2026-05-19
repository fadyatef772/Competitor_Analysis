-- ============================================================================
-- 001_initial_schema.sql
-- Creates the core tables for the competitor intelligence platform.
-- Run this in the Supabase SQL editor.
-- ============================================================================

-- Enable extensions
create extension if not exists "uuid-ossp";
create extension if not exists "pgcrypto";

-- ============================================================================
-- profiles: extends auth.users with application-specific data
-- ============================================================================
create table if not exists public.profiles (
  id            uuid primary key references auth.users(id) on delete cascade,
  email         text not null,
  full_name     text,
  role          text not null default 'user' check (role in ('user', 'admin')),
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now()
);

create index if not exists idx_profiles_email on public.profiles(email);

-- Auto-create profile row on signup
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

-- ============================================================================
-- scrape_jobs: each pipeline run is a job
-- ============================================================================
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

create index if not exists idx_scrape_jobs_user on public.scrape_jobs(user_id);
create index if not exists idx_scrape_jobs_status on public.scrape_jobs(status);
create index if not exists idx_scrape_jobs_created on public.scrape_jobs(created_at desc);

-- ============================================================================
-- brands: a discovered/analyzed Instagram brand
-- ============================================================================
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

create index if not exists idx_brands_user on public.brands(user_id);
create index if not exists idx_brands_job on public.brands(job_id);
create index if not exists idx_brands_category_score on public.brands(category, score desc);
create index if not exists idx_brands_username on public.brands(username);

-- ============================================================================
-- posts: per-post data for a brand
-- ============================================================================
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

create index if not exists idx_posts_brand on public.posts(brand_id);
create index if not exists idx_posts_user on public.posts(user_id);
create index if not exists idx_posts_posted on public.posts(posted_at desc);

-- ============================================================================
-- comments: comments per post with sentiment annotation
-- ============================================================================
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

create index if not exists idx_comments_post on public.comments(post_id);
create index if not exists idx_comments_sentiment on public.comments(sentiment);

-- ============================================================================
-- scrape_cache: replaces file cache, durable across deployments
-- ============================================================================
create table if not exists public.scrape_cache (
  cache_key   text primary key,
  data        jsonb not null,
  expires_at  timestamptz not null,
  created_at  timestamptz not null default now()
);

create index if not exists idx_scrape_cache_expires on public.scrape_cache(expires_at);

-- ============================================================================
-- updated_at triggers
-- ============================================================================
create or replace function public.set_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists trg_profiles_updated on public.profiles;
create trigger trg_profiles_updated before update on public.profiles
  for each row execute function public.set_updated_at();

drop trigger if exists trg_scrape_jobs_updated on public.scrape_jobs;
create trigger trg_scrape_jobs_updated before update on public.scrape_jobs
  for each row execute function public.set_updated_at();

drop trigger if exists trg_brands_updated on public.brands;
create trigger trg_brands_updated before update on public.brands
  for each row execute function public.set_updated_at();
