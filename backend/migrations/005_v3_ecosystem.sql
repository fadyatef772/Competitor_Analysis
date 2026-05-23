-- ============================================================================
-- v3_ecosystem.sql — Connected AI Intelligence Ecosystem
--
-- Adds the columns and join tables required to fan out every scraped post
-- into a fully-connected intelligence graph:
--
--     scrape  →  viral_posts (with visual + caption + prompts)
--             →  hook_library  (via FK source_post_id)
--             →  viral_post_personas (M:N match table to audience_personas)
--
-- All operations are ADDITIVE — no DROP COLUMN, no DROP TABLE. Safe to run on
-- production data and safe to re-run.  Run AFTER v3_fixes.sql.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- 1. viral_posts — ecosystem columns
--    Most existed only as nested keys in design_dna/caption_dna jsonb; we
--    promote the ones we filter, sort, or display by to first-class columns
--    so they can be indexed.
-- ---------------------------------------------------------------------------

-- AI-generated reusable assets per post
ALTER TABLE public.viral_posts
  ADD COLUMN IF NOT EXISTS image_prompt        TEXT,
  ADD COLUMN IF NOT EXISTS caption_prompt      TEXT,
  ADD COLUMN IF NOT EXISTS recreation_brief    TEXT;

-- Psychology
ALTER TABLE public.viral_posts
  ADD COLUMN IF NOT EXISTS psychological_triggers JSONB DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS psych_archetype        TEXT;

-- Visual fingerprint (first-class for filtering & similarity)
ALTER TABLE public.viral_posts
  ADD COLUMN IF NOT EXISTS visual_style       TEXT,
  ADD COLUMN IF NOT EXISTS aesthetic_category TEXT,
  ADD COLUMN IF NOT EXISTS color_palette_name TEXT,
  ADD COLUMN IF NOT EXISTS dominant_colors    JSONB DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS lighting_style     TEXT,
  ADD COLUMN IF NOT EXISTS composition_style  TEXT;

-- Niche / market context (category exists from v2, niche is the user-facing
-- discovery keyword we group by — e.g. "sportswear", "hijab")
ALTER TABLE public.viral_posts
  ADD COLUMN IF NOT EXISTS niche TEXT;

-- Provenance — which scraper produced this row?
ALTER TABLE public.viral_posts
  ADD COLUMN IF NOT EXISTS scraper_source TEXT
  CHECK (scraper_source IN ('playwright','instaloader','og_meta','cache','manual'));

-- Visual embedding — separate semantic space from the caption embedding so we
-- can run "visually similar" search independently of "textually similar".
ALTER TABLE public.viral_posts
  ADD COLUMN IF NOT EXISTS visual_embedding vector(1536);

-- Indexes on the new filterable columns
CREATE INDEX IF NOT EXISTS idx_viral_posts_niche
  ON public.viral_posts (niche);
CREATE INDEX IF NOT EXISTS idx_viral_posts_visual_style
  ON public.viral_posts (visual_style);
CREATE INDEX IF NOT EXISTS idx_viral_posts_aesthetic
  ON public.viral_posts (aesthetic_category);

-- HNSW similarity index for caption embeddings (cosine).
-- HNSW requires pgvector >= 0.5.0; Supabase ships >= 0.7.0.
-- If your project is older, swap `using hnsw` for `using ivfflat`.
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_indexes
    WHERE schemaname='public'
      AND tablename='viral_posts'
      AND indexname='idx_viral_posts_caption_emb_hnsw'
  ) THEN
    BEGIN
      EXECUTE 'CREATE INDEX idx_viral_posts_caption_emb_hnsw '
              'ON public.viral_posts USING hnsw (embedding vector_cosine_ops)';
    EXCEPTION WHEN OTHERS THEN
      -- pgvector too old for HNSW — fall back to ivfflat which has been in
      -- pgvector since 0.4. Lists=100 is a reasonable starting point for
      -- < 1M rows; rebuild with lists=sqrt(rows) once data grows.
      EXECUTE 'CREATE INDEX idx_viral_posts_caption_emb_hnsw '
              'ON public.viral_posts USING ivfflat (embedding vector_cosine_ops) WITH (lists=100)';
    END;
  END IF;
END $$;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_indexes
    WHERE schemaname='public'
      AND tablename='viral_posts'
      AND indexname='idx_viral_posts_visual_emb_hnsw'
  ) THEN
    BEGIN
      EXECUTE 'CREATE INDEX idx_viral_posts_visual_emb_hnsw '
              'ON public.viral_posts USING hnsw (visual_embedding vector_cosine_ops)';
    EXCEPTION WHEN OTHERS THEN
      EXECUTE 'CREATE INDEX idx_viral_posts_visual_emb_hnsw '
              'ON public.viral_posts USING ivfflat (visual_embedding vector_cosine_ops) WITH (lists=100)';
    END;
  END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 2. audience_personas — ecosystem columns
--    The user's persona spec calls for fields that don't exist yet.
-- ---------------------------------------------------------------------------

ALTER TABLE public.audience_personas
  ADD COLUMN IF NOT EXISTS interests              JSONB DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS psychological_drivers  JSONB DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS preferred_visual_style TEXT,
  ADD COLUMN IF NOT EXISTS preferred_hook_types   JSONB DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS niche                  TEXT;

CREATE INDEX IF NOT EXISTS idx_personas_niche
  ON public.audience_personas (niche);

-- ---------------------------------------------------------------------------
-- 3. viral_post_personas — M:N link between viral_posts and audience_personas
--    Each scraped post can match multiple personas with a confidence score.
--    Powers "which posts resonate with this persona?" queries.
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS public.viral_post_personas (
  viral_post_id  UUID NOT NULL REFERENCES public.viral_posts(id)       ON DELETE CASCADE,
  persona_id     UUID NOT NULL REFERENCES public.audience_personas(id) ON DELETE CASCADE,
  user_id        UUID NOT NULL REFERENCES public.profiles(id)          ON DELETE CASCADE,
  match_score    NUMERIC(4,3) DEFAULT 0,          -- 0.000–1.000
  match_reasons  JSONB DEFAULT '[]'::jsonb,       -- ["psych_drivers:competition","visual:dark_cinematic"]
  created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (viral_post_id, persona_id)
);

CREATE INDEX IF NOT EXISTS idx_vpp_persona ON public.viral_post_personas(persona_id);
CREATE INDEX IF NOT EXISTS idx_vpp_user    ON public.viral_post_personas(user_id);
CREATE INDEX IF NOT EXISTS idx_vpp_score   ON public.viral_post_personas(match_score DESC);

-- RLS — same pattern as the other v2 tables
ALTER TABLE public.viral_post_personas ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "vpp_select_own" ON public.viral_post_personas;
CREATE POLICY "vpp_select_own" ON public.viral_post_personas
  FOR SELECT USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "vpp_insert_own" ON public.viral_post_personas;
CREATE POLICY "vpp_insert_own" ON public.viral_post_personas
  FOR INSERT WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "vpp_update_own" ON public.viral_post_personas;
CREATE POLICY "vpp_update_own" ON public.viral_post_personas
  FOR UPDATE USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "vpp_delete_own" ON public.viral_post_personas;
CREATE POLICY "vpp_delete_own" ON public.viral_post_personas
  FOR DELETE USING (auth.uid() = user_id);

-- ---------------------------------------------------------------------------
-- 4. RPC helpers — vector similarity search
--    These are SECURITY DEFINER functions because the calling code holds the
--    user-scoped JWT; we filter by user_id inside the function body.
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION public.match_viral_posts_by_caption(
  query_embedding vector(1536),
  target_user_id  UUID,
  match_count     INTEGER DEFAULT 10,
  match_threshold FLOAT   DEFAULT 0.65
)
RETURNS TABLE (
  id              UUID,
  post_id         TEXT,
  username        TEXT,
  caption         TEXT,
  image_url       TEXT,
  viral_score     NUMERIC,
  hook_type       TEXT,
  similarity      FLOAT
)
LANGUAGE sql STABLE
AS $$
  SELECT
    vp.id, vp.post_id, vp.username, vp.caption, vp.image_url,
    vp.viral_score, vp.hook_type,
    1 - (vp.embedding <=> query_embedding) AS similarity
  FROM public.viral_posts vp
  WHERE vp.user_id = target_user_id
    AND vp.embedding IS NOT NULL
    AND 1 - (vp.embedding <=> query_embedding) > match_threshold
  ORDER BY vp.embedding <=> query_embedding
  LIMIT match_count;
$$;

CREATE OR REPLACE FUNCTION public.match_viral_posts_by_visual(
  query_embedding vector(1536),
  target_user_id  UUID,
  match_count     INTEGER DEFAULT 10,
  match_threshold FLOAT   DEFAULT 0.65
)
RETURNS TABLE (
  id                 UUID,
  post_id            TEXT,
  username           TEXT,
  image_url          TEXT,
  visual_style       TEXT,
  aesthetic_category TEXT,
  viral_score        NUMERIC,
  similarity         FLOAT
)
LANGUAGE sql STABLE
AS $$
  SELECT
    vp.id, vp.post_id, vp.username, vp.image_url,
    vp.visual_style, vp.aesthetic_category, vp.viral_score,
    1 - (vp.visual_embedding <=> query_embedding) AS similarity
  FROM public.viral_posts vp
  WHERE vp.user_id = target_user_id
    AND vp.visual_embedding IS NOT NULL
    AND 1 - (vp.visual_embedding <=> query_embedding) > match_threshold
  ORDER BY vp.visual_embedding <=> query_embedding
  LIMIT match_count;
$$;

-- ---------------------------------------------------------------------------
-- 5. Optional analytic view — top patterns per niche (no rows by default;
--    materialise later if it gets slow).
-- ---------------------------------------------------------------------------

CREATE OR REPLACE VIEW public.viral_patterns_by_niche AS
SELECT
  vp.user_id,
  vp.niche,
  vp.hook_type,
  vp.visual_style,
  vp.aesthetic_category,
  COUNT(*)                              AS post_count,
  AVG(vp.viral_score)::numeric(5,2)     AS avg_viral_score,
  AVG(vp.engagement_rate)::numeric(8,4) AS avg_engagement_rate
FROM public.viral_posts vp
WHERE vp.niche IS NOT NULL
GROUP BY vp.user_id, vp.niche, vp.hook_type, vp.visual_style, vp.aesthetic_category
HAVING COUNT(*) >= 2;

-- ============================================================================
-- End of v3_ecosystem.sql
-- ============================================================================
