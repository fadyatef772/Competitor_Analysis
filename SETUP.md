# Competitor Intel — Connected AI Ecosystem v3

> **هذا هو المشروع كامل بعد كل التعديلات (Stages A→F).** انت بتشغّله من
> الصفر — مفيش حاجة لازم تركّبها فوق نسخة قديمة.
>
> **This is the complete project with all Stage A→F changes applied.**
> Run from scratch — no patch to apply over an old version.

## What this project does

An AI-powered Instagram competitor-intelligence platform that scrapes
brand accounts, analyses their viral patterns, generates AI prompts that
recreate the visual style, and builds a connected intelligence graph
(viral_posts ↔ hooks ↔ personas ↔ embeddings) with semantic similarity
search and AI content generation.

## Architecture (one-line)

```
Playwright scrape → IGScraperFacade → EcosystemWriter
                                       ├─ viral_posts (+ AI prompts + visual + embeddings)
                                       ├─ hook_library
                                       └─ viral_post_personas
                                              ↓
                            /similar-posts  +  /generate-content (Gemini today, Anthropic in prod)
```

---

## Prerequisites

| Tool | Version | Why |
|---|---|---|
| Python | 3.12+ | Backend runtime |
| Node.js | 20+ | Frontend build |
| Docker | optional | If you deploy via Dockerfile |
| Supabase project | active | DB + auth + storage + pgvector |
| Gemini API key | free tier OK | Vision + embeddings (dev) |

---

## Setup — Step by step

### 1. Backend env file

```bash
cd backend
cp .env.example .env
```

Fill in `.env` with your real values. The keys you need:

```
SUPABASE_URL=https://<your-project>.supabase.co
SUPABASE_ANON_KEY=<your-anon-key>
SUPABASE_SERVICE_ROLE_KEY=<your-service-role-key>
SUPABASE_JWT_SECRET=<your-jwt-secret>

# For Stage E (Gemini vision + embeddings)
LLM_PROVIDER=gemini
GEMINI_API_KEY=<get-from-aistudio.google.com>

# Optional
BROWSER_POOL_MAX_CONTEXTS=12
INSTAGRAM_USERNAME=<optional>
INSTAGRAM_PASSWORD=<optional>
```

### 2. Frontend env file

```bash
cd frontend
cp .env.example .env.local
```

Fill in:
```
VITE_SUPABASE_URL=https://<your-project>.supabase.co
VITE_SUPABASE_ANON_KEY=<your-anon-key>
VITE_API_BASE_URL=http://localhost:8000
```

### 3. Run the database migration

Open Supabase → SQL Editor → paste the contents of one of these
(they're identical mirrors):

```
supabase/v3_ecosystem.sql                              ← recommended
supabase/migrations/20260519000005_v3_ecosystem.sql
backend/migrations/005_v3_ecosystem.sql
```

Click **Run**. It's additive only (`ADD COLUMN IF NOT EXISTS`,
`CREATE TABLE IF NOT EXISTS`) so it's safe even if you ran a previous
version.

Quick verification queries:
```sql
SELECT to_regclass('public.viral_post_personas') AS join_table;          -- expect non-null
SELECT proname FROM pg_proc
 WHERE proname IN ('match_viral_posts_by_caption','match_viral_posts_by_visual');  -- expect 2 rows
```

### 4. Backend dependencies

```bash
cd backend
pip install -r requirements.txt
playwright install chromium
```

> ⚠️ Do not bump `google-generativeai==0.8.3`. The newer `google-genai >= 2.x`
> requires `httpx >= 0.28`, which conflicts with `supabase 2.10.0` (httpx<0.28).

### 5. Frontend dependencies

```bash
cd frontend
npm install
```

### 6. Run locally

Terminal 1 (backend):
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

You should see in the logs:
```
🚀 browser_pool_ready max_concurrent_contexts=12 authenticated=False
llm_client_ready provider=gemini
```

Terminal 2 (frontend):
```bash
cd frontend
npm run dev
```

Open http://localhost:5173 → log in → click **Instagram Intel** in the
sidebar (under Discover).

### 7. Smoke test

Try the 4 tabs in order:

1. **Discover** — type `Hijab Fashion` → click Discover → brand cards appear
2. **Top Viral** — click "Analyze top viral" → posts appear with AI metadata
3. **Similar Posts** — click "Similar by caption" → returns matches (empty
   until you have prior scraped data — that's expected)
4. **Generate Content** — fill niche + intent → AI brief comes back

Verify writes landed:
```sql
SELECT COUNT(*) FROM viral_posts WHERE niche IS NOT NULL;
SELECT COUNT(*) FROM viral_post_personas;
SELECT COUNT(*) FROM hook_library;
```

---

## Deploy

### Backend (Railway)

1. Connect this repo on Railway
2. Railway auto-detects the `backend/Dockerfile`
3. Set env vars (same as `backend/.env` above, plus):
   - `PORT` is set automatically by Railway
4. First build is ~4–6 min (downloads Chromium ~300MB). Subsequent
   builds layer-cache and finish in ~30s.
5. Health check: `/health` returns 200

### Frontend (Vercel / Netlify / Railway)

1. Connect this repo
2. Build command: `npm run build`
3. Output dir: `dist`
4. Env vars (production):
   - `VITE_SUPABASE_URL`
   - `VITE_SUPABASE_ANON_KEY`
   - `VITE_API_BASE_URL=<your-backend-url>`

### Switching to Anthropic in production

When ready, flip ONE env var on the backend:

```bash
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

Redeploy. Every Gemini call (text + vision) now routes through Claude.
**No code change required.** Embeddings will fall back to zero vectors
on Anthropic (this is fine — the similarity RPCs filter NULL embeddings).

---

## What was changed in Stages A–F

| Stage | Title | Files |
|---|---|---|
| A | Fix `TypeError` on `/visual-analysis` (signature mismatch) | `visual_analyzer.py`, `routers/instagram.py` |
| B | Dockerfile: Alpine → Debian-slim, Chromium baked in | `Dockerfile`, `requirements.txt` |
| D | Connected ecosystem: facade, writer, migration | 9 files (new + edits) |
| C | Browser pool in lifespan, OG-meta + URL fallback chain | 5 files |
| E | Gemini vision + embeddings + content generator | 8 files |
| F | Frontend `/instagram` page with 4-tab flow | 6 files |

Architectural summary:

```
backend/app/services/scraping/
    browser_pool.py          ← NEW: app-level Chromium singleton
    facade.py                ← NEW: Playwright → instaloader → mock fallback
    playwright_scraper.py    ← REFACTORED: accepts pool, OG fallback, URL fallback
    stealth_scripts.py       ← +EXTRACT_OG_META_JS
    mock_data.py             ← +get_mock_post +get_mock_niche_brands

backend/app/services/intelligence/
    ecosystem_writer.py      ← NEW: atomic fan-out + embeddings update
    vision_extractor.py      ← NEW: Gemini structured visual fingerprint
    embeddings.py            ← NEW: caption + visual embeddings, padded to 1536-dim

backend/app/services/
    llm_client.py            ← REWRITE: Gemini + vision() + embed() + provider swap

backend/app/services/analysis/
    visual_analyzer.py       ← Signature fixes + Gemini hybrid merge

backend/app/routers/
    instagram.py             ← REWRITE: 8 endpoints, all funnel through EcosystemWriter
    niche.py                 ← uses facade now
    [+ competitor_pipeline.py uses facade]

backend/migrations/005_v3_ecosystem.sql (+ 2 mirrors)
    ← +viral_posts ecosystem columns (image_prompt, caption_prompt, visual_style,
      psychological_triggers, dominant_colors, niche, visual_embedding, etc.)
    ← +viral_post_personas M:N join table
    ← +match_viral_posts_by_caption RPC
    ← +match_viral_posts_by_visual RPC
    ← +viral_patterns_by_niche analytic view
    ← +HNSW indexes on both vector columns

frontend/src/
    types/instagram.ts                    ← NEW: TypeScript contracts
    services/api/instagram.ts             ← NEW: instagramApi client
    hooks/useInstagram.ts                 ← NEW: 8 React Query hooks
    pages/InstagramIntelPage.tsx          ← NEW: 4-tab connected flow
    App.tsx                               ← +/instagram route
    layouts/AppLayout.tsx                 ← +sidebar nav link
```

---

## دليل سريع بالعربي

ده المشروع كامل بعد كل التعديلات. مش لازم تركّب أي patch — اشغل من الصفر.

**خطوات التشغيل:**

1. `cd backend && cp .env.example .env` — املأ المفاتيح (Supabase + Gemini)
2. `cd frontend && cp .env.example .env.local` — املأ Supabase URL/key
3. شغّل migration `supabase/v3_ecosystem.sql` في Supabase SQL Editor
4. `cd backend && pip install -r requirements.txt && playwright install chromium`
5. `cd frontend && npm install`
6. شغّل البـ backend في terminal والـ frontend في terminal تاني
7. افتح http://localhost:5173 → اعمل login → اضغط Instagram Intel من الـ sidebar

**أهم حاجة في الـ .env:**
```
LLM_PROVIDER=gemini
GEMINI_API_KEY=<from aistudio.google.com>
```

لما تكون جاهز لـ production، بدّل سطر واحد بس:
```
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

كل الـ Gemini calls هتروح على Claude بدون أي تغيير في الكود.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Backend boot: `_PLAYWRIGHT_AVAILABLE=False` | Playwright not installed in env | `pip install playwright && playwright install chromium` |
| `503 playwright_unavailable` on Railway | Old Alpine Dockerfile cached | Force-rebuild on Railway; verify `Dockerfile` starts with `python:3.12-slim-bookworm` |
| Gemini calls fail | Missing/invalid `GEMINI_API_KEY` | Get key from aistudio.google.com → set in `.env` |
| Frontend build fails on `tsc` | Pre-existing TS 7.0 deprecation warning | Ignore — add `"ignoreDeprecations": "6.0"` to tsconfig if it blocks CI |
| `/similar-posts` returns empty | No prior scrape data in DB | Run `/scrape-profile` or `/top-viral-posts` on a few brands first |
| Migration says "column already exists" | Migration already ran | Safe to ignore — migration is idempotent |
