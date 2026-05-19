-- ============================================================================
-- 002_rls_policies.sql
-- Row Level Security: defense-in-depth so users can only access their own data.
-- The backend service role bypasses RLS; user-context queries enforce it.
-- ============================================================================

alter table public.profiles      enable row level security;
alter table public.scrape_jobs   enable row level security;
alter table public.brands        enable row level security;
alter table public.posts         enable row level security;
alter table public.comments      enable row level security;
alter table public.scrape_cache  enable row level security;

-- ============================================================================
-- profiles
-- ============================================================================
drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own" on public.profiles
  for select using (auth.uid() = id);

drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own" on public.profiles
  for update using (auth.uid() = id) with check (auth.uid() = id);

-- ============================================================================
-- scrape_jobs
-- ============================================================================
drop policy if exists "scrape_jobs_select_own" on public.scrape_jobs;
create policy "scrape_jobs_select_own" on public.scrape_jobs
  for select using (auth.uid() = user_id);

drop policy if exists "scrape_jobs_insert_own" on public.scrape_jobs;
create policy "scrape_jobs_insert_own" on public.scrape_jobs
  for insert with check (auth.uid() = user_id);

drop policy if exists "scrape_jobs_update_own" on public.scrape_jobs;
create policy "scrape_jobs_update_own" on public.scrape_jobs
  for update using (auth.uid() = user_id);

drop policy if exists "scrape_jobs_delete_own" on public.scrape_jobs;
create policy "scrape_jobs_delete_own" on public.scrape_jobs
  for delete using (auth.uid() = user_id);

-- ============================================================================
-- brands
-- ============================================================================
drop policy if exists "brands_select_own" on public.brands;
create policy "brands_select_own" on public.brands
  for select using (auth.uid() = user_id);

drop policy if exists "brands_insert_own" on public.brands;
create policy "brands_insert_own" on public.brands
  for insert with check (auth.uid() = user_id);

drop policy if exists "brands_update_own" on public.brands;
create policy "brands_update_own" on public.brands
  for update using (auth.uid() = user_id);

drop policy if exists "brands_delete_own" on public.brands;
create policy "brands_delete_own" on public.brands
  for delete using (auth.uid() = user_id);

-- ============================================================================
-- posts
-- ============================================================================
drop policy if exists "posts_select_own" on public.posts;
create policy "posts_select_own" on public.posts
  for select using (auth.uid() = user_id);

drop policy if exists "posts_insert_own" on public.posts;
create policy "posts_insert_own" on public.posts
  for insert with check (auth.uid() = user_id);

drop policy if exists "posts_delete_own" on public.posts;
create policy "posts_delete_own" on public.posts
  for delete using (auth.uid() = user_id);

-- ============================================================================
-- comments
-- ============================================================================
drop policy if exists "comments_select_own" on public.comments;
create policy "comments_select_own" on public.comments
  for select using (auth.uid() = user_id);

drop policy if exists "comments_insert_own" on public.comments;
create policy "comments_insert_own" on public.comments
  for insert with check (auth.uid() = user_id);

-- ============================================================================
-- scrape_cache: shared across users to maximize cache hit rate.
-- Backend uses service_role to read/write — never expose to anon role.
-- ============================================================================
drop policy if exists "scrape_cache_no_public" on public.scrape_cache;
create policy "scrape_cache_no_public" on public.scrape_cache
  for all using (false);

-- ============================================================================
-- Storage buckets (run via Supabase dashboard or manually):
--
-- 1. Create bucket "brand-images" (public read)
-- 2. Storage policy for brand-images:
--    drop policy if exists "brand_images_read" on storage.objects;
--    create policy "brand_images_read" on storage.objects
--      for select using (bucket_id = 'brand-images');
-- ============================================================================
