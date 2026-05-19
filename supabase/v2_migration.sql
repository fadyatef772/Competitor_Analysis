-- ============================================================================
-- v2_migration.sql
-- AI-Powered Viral Marketing Intelligence OS — new tables
-- Run AFTER reset_and_setup.sql (which creates the base v1 tables).
-- Safe to re-run (idempotent).
-- ============================================================================

-- Enable pgvector for semantic search (run once per project)
-- If pgvector is not available on your Supabase plan, embeddings are stored as
-- jsonb arrays and this line is the only one that will fail — safe to skip.
create extension if not exists vector;

-- ============================================================================
-- 1. viral_posts — ranked viral content across all brands
-- ============================================================================
create table if not exists public.viral_posts (
  id                   uuid primary key default uuid_generate_v4(),
  user_id              uuid not null references public.profiles(id) on delete cascade,
  brand_id             uuid references public.brands(id) on delete set null,
  post_id              text not null,
  username             text not null,
  caption              text,
  image_url            text,
  is_video             boolean default false,
  likes                integer default 0,
  comments_count       integer default 0,
  views                integer default 0,
  posted_at            timestamptz,

  -- Viral scoring (v2)
  viral_score          numeric(5,2) default 0,
  engagement_score     numeric(5,2) default 0,
  trend_influence      numeric(5,2) default 0,
  audience_resonance   numeric(5,2) default 0,
  engagement_rate      numeric(8,4) default 0,

  -- Content DNA
  hook_type            text,  -- curiosity|emotional|social_proof|storytelling|direct
  hook_text            text,
  caption_dna          jsonb default '{}'::jsonb,
  hashtag_dna          jsonb default '[]'::jsonb,
  design_dna           jsonb default '{}'::jsonb,

  -- AI analysis
  reverse_engineered   jsonb default '{}'::jsonb,
  why_it_worked        text,
  emotional_triggers   jsonb default '[]'::jsonb,
  cta_type             text,

  -- Embedding (pgvector 1536d = AraBERT 768 + CLIP 512 + padding)
  embedding            vector(1536),

  category             text,
  scraped_at           timestamptz default now(),
  created_at           timestamptz not null default now()
);

create index if not exists idx_viral_posts_user      on public.viral_posts(user_id);
create index if not exists idx_viral_posts_brand     on public.viral_posts(brand_id);
create index if not exists idx_viral_posts_score     on public.viral_posts(viral_score desc);
create index if not exists idx_viral_posts_posted    on public.viral_posts(posted_at desc);
create index if not exists idx_viral_posts_hook_type on public.viral_posts(hook_type);
create index if not exists idx_viral_posts_username  on public.viral_posts(username);

-- ============================================================================
-- 2. hook_library — extracted reusable hook frameworks
-- ============================================================================
create table if not exists public.hook_library (
  id               uuid primary key default uuid_generate_v4(),
  user_id          uuid not null references public.profiles(id) on delete cascade,
  source_post_id   uuid references public.viral_posts(id) on delete set null,
  username         text,

  hook_type        text not null check (hook_type in (
                     'curiosity','emotional','social_proof','storytelling','direct',
                     'urgency','exclusivity','transformation','question','controversy'
                   )),
  hook_text        text not null,
  hook_framework   text,         -- "X → Y → CTA" structural template
  emotional_intent text,         -- the emotion it triggers
  niche            text,         -- fashion|skincare|restaurant|fitness|…
  language         text default 'ar',

  -- Performance context
  avg_engagement_rate numeric(8,4) default 0,
  times_seen          integer default 1,
  virality_signal     numeric(5,2) default 0,

  -- AI variations
  ai_variations    jsonb default '[]'::jsonb,

  -- Embedding
  embedding        vector(1536),

  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now()
);

create index if not exists idx_hooks_user      on public.hook_library(user_id);
create index if not exists idx_hooks_type      on public.hook_library(hook_type);
create index if not exists idx_hooks_niche     on public.hook_library(niche);
create index if not exists idx_hooks_virality  on public.hook_library(virality_signal desc);

-- ============================================================================
-- 3. trend_alerts — detected emerging trends and format shifts
-- ============================================================================
create table if not exists public.trend_alerts (
  id               uuid primary key default uuid_generate_v4(),
  user_id          uuid not null references public.profiles(id) on delete cascade,
  category         text,
  trend_type       text not null check (trend_type in (
                     'format','hook','design','hashtag','creator','niche','audience'
                   )),
  title            text not null,
  description      text,
  evidence         jsonb default '[]'::jsonb,  -- list of supporting posts/metrics

  -- Velocity
  velocity_score   numeric(5,2) default 0,
  momentum         text check (momentum in ('rising','peak','declining','new')),
  pct_change_7d    numeric(6,2) default 0,

  is_read          boolean default false,
  detected_at      timestamptz not null default now(),
  created_at       timestamptz not null default now()
);

create index if not exists idx_trends_user     on public.trend_alerts(user_id);
create index if not exists idx_trends_velocity on public.trend_alerts(velocity_score desc);
create index if not exists idx_trends_unread   on public.trend_alerts(user_id, is_read) where not is_read;
create index if not exists idx_trends_detected on public.trend_alerts(detected_at desc);

-- ============================================================================
-- 4. audience_personas — LLM-synthesized audience archetypes
-- ============================================================================
create table if not exists public.audience_personas (
  id               uuid primary key default uuid_generate_v4(),
  user_id          uuid not null references public.profiles(id) on delete cascade,
  brand_id         uuid references public.brands(id) on delete cascade,
  competitor_id    uuid references public.competitor_analyses(id) on delete cascade,

  persona_name     text not null,      -- "Egyptian university student — affordable aesthetic"
  age_range        text,               -- "18-24"
  gender           text,
  archetype        text,               -- "aspirational fashionista"

  motivations      jsonb default '[]'::jsonb,
  pain_points      jsonb default '[]'::jsonb,
  desires          jsonb default '[]'::jsonb,
  objections       jsonb default '[]'::jsonb,
  language_patterns jsonb default '[]'::jsonb,
  buying_triggers  jsonb default '[]'::jsonb,

  dominant_sentiment text,
  comment_sample_count integer default 0,
  confidence_score  numeric(4,3) default 0,

  -- Embedding
  embedding        vector(1536),

  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now()
);

create index if not exists idx_personas_user        on public.audience_personas(user_id);
create index if not exists idx_personas_brand       on public.audience_personas(brand_id);
create index if not exists idx_personas_competitor  on public.audience_personas(competitor_id);

-- ============================================================================
-- 5. saved_collections — user's inspiration library (folders)
-- ============================================================================
create table if not exists public.saved_collections (
  id          uuid primary key default uuid_generate_v4(),
  user_id     uuid not null references public.profiles(id) on delete cascade,
  name        text not null,
  description text,
  color       text default '#6366f1',
  icon        text default 'bookmark',
  item_count  integer default 0,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);

create index if not exists idx_collections_user on public.saved_collections(user_id);

-- ============================================================================
-- 6. collection_items — items saved into collections
-- ============================================================================
create table if not exists public.collection_items (
  id              uuid primary key default uuid_generate_v4(),
  user_id         uuid not null references public.profiles(id) on delete cascade,
  collection_id   uuid not null references public.saved_collections(id) on delete cascade,

  -- What was saved (one of these is populated)
  viral_post_id   uuid references public.viral_posts(id) on delete cascade,
  hook_id         uuid references public.hook_library(id) on delete cascade,

  -- Denormalized for quick display without joins
  item_type       text not null check (item_type in ('viral_post','hook','caption','hashtag_set','persona')),
  item_preview    jsonb default '{}'::jsonb,  -- thumbnail, hook_text, etc.
  tags            text[] default '{}',
  notes           text,

  created_at      timestamptz not null default now(),
  unique (collection_id, viral_post_id),
  unique (collection_id, hook_id)
);

create index if not exists idx_collection_items_collection on public.collection_items(collection_id);
create index if not exists idx_collection_items_user       on public.collection_items(user_id);

-- ============================================================================
-- 7. niche_scans — discovery results per niche/category
-- ============================================================================
create table if not exists public.niche_scans (
  id              uuid primary key default uuid_generate_v4(),
  user_id         uuid not null references public.profiles(id) on delete cascade,
  niche           text not null,       -- "hijab fashion", "streetwear", "skincare"
  input_type      text default 'keyword' check (input_type in ('keyword','username','hashtag','url')),
  input_value     text,
  status          text not null default 'pending'
                    check (status in ('pending','scanning','analyzing','completed','failed')),
  progress        integer default 0 check (progress between 0 and 100),
  error_message   text,

  -- Results
  top_brands      jsonb default '[]'::jsonb,
  market_gaps     jsonb default '[]'::jsonb,
  trend_snapshot  jsonb default '{}'::jsonb,
  brand_count     integer default 0,

  started_at      timestamptz,
  completed_at    timestamptz,
  created_at      timestamptz not null default now(),
  updated_at      timestamptz not null default now()
);

create index if not exists idx_niche_scans_user   on public.niche_scans(user_id);
create index if not exists idx_niche_scans_niche  on public.niche_scans(niche);
create index if not exists idx_niche_scans_status on public.niche_scans(status);

-- ============================================================================
-- 8. knowledge_items — persistent AI marketing memory (vector KB)
-- ============================================================================
create table if not exists public.knowledge_items (
  id           uuid primary key default uuid_generate_v4(),
  user_id      uuid not null references public.profiles(id) on delete cascade,
  item_type    text not null check (item_type in (
                 'hook','caption_framework','visual_framework','cta_system',
                 'hashtag_cluster','persona','trend','competitor_insight'
               )),
  title        text not null,
  content      text not null,
  metadata     jsonb default '{}'::jsonb,
  source       text,               -- username / post_id / trend_id
  niche        text,
  language     text default 'ar',
  tags         text[] default '{}',
  quality_score numeric(4,3) default 0,

  -- pgvector embedding for semantic search
  embedding    vector(1536),

  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now()
);

create index if not exists idx_knowledge_user  on public.knowledge_items(user_id);
create index if not exists idx_knowledge_type  on public.knowledge_items(item_type);
create index if not exists idx_knowledge_niche on public.knowledge_items(niche);
-- IVFFlat index for fast approximate nearest-neighbor search
-- create index if not exists idx_knowledge_embedding on public.knowledge_items
--   using ivfflat (embedding vector_cosine_ops) with (lists = 100);

-- ============================================================================
-- 9. Triggers for updated_at on new tables
-- ============================================================================
create trigger trg_hook_library_updated before update on public.hook_library
  for each row execute function public.set_updated_at();
create trigger trg_personas_updated before update on public.audience_personas
  for each row execute function public.set_updated_at();
create trigger trg_collections_updated before update on public.saved_collections
  for each row execute function public.set_updated_at();
create trigger trg_niche_scans_updated before update on public.niche_scans
  for each row execute function public.set_updated_at();
create trigger trg_knowledge_updated before update on public.knowledge_items
  for each row execute function public.set_updated_at();

-- ============================================================================
-- 10. RLS policies for new tables
-- ============================================================================
alter table public.viral_posts        enable row level security;
alter table public.hook_library       enable row level security;
alter table public.trend_alerts       enable row level security;
alter table public.audience_personas  enable row level security;
alter table public.saved_collections  enable row level security;
alter table public.collection_items   enable row level security;
alter table public.niche_scans        enable row level security;
alter table public.knowledge_items    enable row level security;

-- viral_posts
drop policy if exists "viral_posts_select_own" on public.viral_posts;
create policy "viral_posts_select_own" on public.viral_posts for select using (auth.uid() = user_id);
drop policy if exists "viral_posts_insert_own" on public.viral_posts;
create policy "viral_posts_insert_own" on public.viral_posts for insert with check (auth.uid() = user_id);
drop policy if exists "viral_posts_delete_own" on public.viral_posts;
create policy "viral_posts_delete_own" on public.viral_posts for delete using (auth.uid() = user_id);

-- hook_library
drop policy if exists "hooks_select_own" on public.hook_library;
create policy "hooks_select_own" on public.hook_library for select using (auth.uid() = user_id);
drop policy if exists "hooks_insert_own" on public.hook_library;
create policy "hooks_insert_own" on public.hook_library for insert with check (auth.uid() = user_id);
drop policy if exists "hooks_update_own" on public.hook_library;
create policy "hooks_update_own" on public.hook_library for update using (auth.uid() = user_id);
drop policy if exists "hooks_delete_own" on public.hook_library;
create policy "hooks_delete_own" on public.hook_library for delete using (auth.uid() = user_id);

-- trend_alerts
drop policy if exists "trends_select_own" on public.trend_alerts;
create policy "trends_select_own" on public.trend_alerts for select using (auth.uid() = user_id);
drop policy if exists "trends_insert_own" on public.trend_alerts;
create policy "trends_insert_own" on public.trend_alerts for insert with check (auth.uid() = user_id);
drop policy if exists "trends_update_own" on public.trend_alerts;
create policy "trends_update_own" on public.trend_alerts for update using (auth.uid() = user_id);

-- audience_personas
drop policy if exists "personas_select_own" on public.audience_personas;
create policy "personas_select_own" on public.audience_personas for select using (auth.uid() = user_id);
drop policy if exists "personas_insert_own" on public.audience_personas;
create policy "personas_insert_own" on public.audience_personas for insert with check (auth.uid() = user_id);
drop policy if exists "personas_delete_own" on public.audience_personas;
create policy "personas_delete_own" on public.audience_personas for delete using (auth.uid() = user_id);

-- saved_collections
drop policy if exists "collections_select_own" on public.saved_collections;
create policy "collections_select_own" on public.saved_collections for select using (auth.uid() = user_id);
drop policy if exists "collections_insert_own" on public.saved_collections;
create policy "collections_insert_own" on public.saved_collections for insert with check (auth.uid() = user_id);
drop policy if exists "collections_update_own" on public.saved_collections;
create policy "collections_update_own" on public.saved_collections for update using (auth.uid() = user_id);
drop policy if exists "collections_delete_own" on public.saved_collections;
create policy "collections_delete_own" on public.saved_collections for delete using (auth.uid() = user_id);

-- collection_items
drop policy if exists "coll_items_select_own" on public.collection_items;
create policy "coll_items_select_own" on public.collection_items for select using (auth.uid() = user_id);
drop policy if exists "coll_items_insert_own" on public.collection_items;
create policy "coll_items_insert_own" on public.collection_items for insert with check (auth.uid() = user_id);
drop policy if exists "coll_items_delete_own" on public.collection_items;
create policy "coll_items_delete_own" on public.collection_items for delete using (auth.uid() = user_id);

-- niche_scans
drop policy if exists "niche_select_own" on public.niche_scans;
create policy "niche_select_own" on public.niche_scans for select using (auth.uid() = user_id);
drop policy if exists "niche_insert_own" on public.niche_scans;
create policy "niche_insert_own" on public.niche_scans for insert with check (auth.uid() = user_id);
drop policy if exists "niche_update_own" on public.niche_scans;
create policy "niche_update_own" on public.niche_scans for update using (auth.uid() = user_id);
drop policy if exists "niche_delete_own" on public.niche_scans;
create policy "niche_delete_own" on public.niche_scans for delete using (auth.uid() = user_id);

-- knowledge_items
drop policy if exists "knowledge_select_own" on public.knowledge_items;
create policy "knowledge_select_own" on public.knowledge_items for select using (auth.uid() = user_id);
drop policy if exists "knowledge_insert_own" on public.knowledge_items;
create policy "knowledge_insert_own" on public.knowledge_items for insert with check (auth.uid() = user_id);
drop policy if exists "knowledge_update_own" on public.knowledge_items;
create policy "knowledge_update_own" on public.knowledge_items for update using (auth.uid() = user_id);
drop policy if exists "knowledge_delete_own" on public.knowledge_items;
create policy "knowledge_delete_own" on public.knowledge_items for delete using (auth.uid() = user_id);
