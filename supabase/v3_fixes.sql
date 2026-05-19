-- ============================================================================
-- v3_fixes.sql — Production correctness fixes for v2 intelligence tables
-- Run AFTER v2_migration.sql
-- Safe to re-run (uses IF NOT EXISTS / DO $$ blocks)
-- ============================================================================

-- 1. viral_posts — add unique constraint so upserts work correctly
--    (ON CONFLICT requires a constraint, not just an index)
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'viral_posts_user_post_username_key'
  ) THEN
    ALTER TABLE public.viral_posts
      ADD CONSTRAINT viral_posts_user_post_username_key
      UNIQUE (user_id, post_id, username);
  END IF;
END $$;

-- 2. hook_library — add dedup_key column + unique constraint for safe upserts
ALTER TABLE public.hook_library
  ADD COLUMN IF NOT EXISTS dedup_key TEXT;

-- Backfill dedup_key for any existing rows
UPDATE public.hook_library
  SET dedup_key = left(hook_text, 200)
  WHERE dedup_key IS NULL;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'hook_library_user_dedup_key'
  ) THEN
    ALTER TABLE public.hook_library
      ADD CONSTRAINT hook_library_user_dedup_key
      UNIQUE (user_id, dedup_key);
  END IF;
END $$;

-- 3. audience_personas — add marketing_message column
ALTER TABLE public.audience_personas
  ADD COLUMN IF NOT EXISTS marketing_message TEXT;

-- 4. trend_alerts — add dedup guard: don't insert the same trend twice within 24h
--    We enforce this at the application layer, but add an index to speed the check
CREATE INDEX IF NOT EXISTS idx_trends_dedup
  ON public.trend_alerts (user_id, title, detected_at DESC);

-- 5. viral_posts — allow update (needed for re-runs with richer data)
DROP POLICY IF EXISTS "viral_posts_update_own" ON public.viral_posts;
CREATE POLICY "viral_posts_update_own" ON public.viral_posts
  FOR UPDATE USING (auth.uid() = user_id);

-- 6. hook_library — allow update of ai_variations etc
-- (policy already exists from v2, but ensure it's correct)
DROP POLICY IF EXISTS "hooks_update_own" ON public.hook_library;
CREATE POLICY "hooks_update_own" ON public.hook_library
  FOR UPDATE USING (auth.uid() = user_id);

-- 7. audience_personas — allow update (re-running persona extraction on same competitor)
DROP POLICY IF EXISTS "personas_update_own" ON public.audience_personas;
CREATE POLICY "personas_update_own" ON public.audience_personas
  FOR UPDATE USING (auth.uid() = user_id);
