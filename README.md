# ViralOS — AI-Powered Viral Marketing Intelligence Platform

<div align="center">

[![CI Backend](https://github.com/fadyatef772/Competitor_Analysis/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/fadyatef772/Competitor_Analysis/actions/workflows/backend-ci.yml)
[![CI Frontend](https://github.com/fadyatef772/Competitor_Analysis/actions/workflows/frontend-ci.yml/badge.svg)](https://github.com/fadyatef772/Competitor_Analysis/actions/workflows/frontend-ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://python.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-blue.svg)](https://typescriptlang.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB.svg)](https://reactjs.org)

**Production-grade Viral Marketing Intelligence OS for the Arabic market.**  
Reverse-engineer what makes content go viral, extract hook frameworks, detect emerging trends,  
and synthesize audience personas — all from live Instagram data.

[Live Demo](#) · [API Docs](#api-reference) · [Quick Start](#quick-start) · [Architecture](#architecture)

</div>

---

## Product Vision

The Arabic digital market — particularly Egyptian fashion, beauty, and lifestyle — is growing faster than any Western analytics tool can track. Brand managers and growth marketers are flying blind, manually scrolling competitors' feeds trying to understand what works.

**ViralOS** solves this by automating the entire competitive intelligence stack:
- Scrape any public Instagram profile or hashtag
- Score every post on a proprietary Viral Intelligence framework
- Extract the hook patterns, emotional triggers, and CTAs that drive engagement
- Detect emerging trends before they peak
- Synthesize audience personas from real comment psychology
- Deliver everything in a clean, actionable dashboard

---

## Features

### Intelligence Engine
- **Viral Scoring** — Multi-factor viral score (engagement rate, velocity, recency, media type)
- **Hook Extraction** — 10-category hook classification (curiosity, urgency, social proof, transformation, etc.)
- **Content DNA** — Tone, emoji usage, hashtag clusters, CTA patterns per post
- **Reverse Engineering** — AI-generated "Why It Worked" analysis for top-performing content
- **Sentiment Analysis** — VADER + Arabic dialect lexicon for comment sentiment
- **Trend Detection** — Time-series pattern detection across hashtag and format signals

### Audience Intelligence
- **Persona Synthesis** — AI-synthesized buyer archetypes from comment data
- **Buying Intent Signals** — Egyptian Arabic buying signal lexicon (اشتريت, بكام, للطلب...)
- **Language Pattern Extraction** — Dialect-aware comment clustering

### Discovery Tools
- **Competitor Analysis** — Deep-dive any public Instagram account on demand
- **Niche Scanner** — Discover the top Egyptian brands in any market niche
- **Market Overview** — Aggregate engagement benchmarks by category
- **Egypt Market Filter** — 4-heuristic scoring (bio keywords, Arabic script, dialect, location)

### Platform
- **Viral Gallery** — Browse and filter top-performing posts by hook type and viral score
- **Hook Library** — Reusable hook frameworks sorted by virality signal with AI variation generator
- **Trend Alert Center** — Real-time trend signals with momentum tracking (rising/peak/declining)
- **Collections** — Save and organize hooks, posts, and frameworks into custom libraries
- **Scrape Jobs** — Background job queue with live progress tracking
- **JWT Auth** — Row-level security via Supabase Auth

---

## Screenshots

> _Dashboard, Viral Gallery, Hook Library, Trend Alerts, Audience Personas_

| Dashboard | Viral Gallery |
|-----------|--------------|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Viral Gallery](docs/screenshots/viral-gallery.png) |

| Hook Library | Trend Alerts |
|-------------|-------------|
| ![Hook Library](docs/screenshots/hook-library.png) | ![Trends](docs/screenshots/trends.png) |

> Add screenshots to `docs/screenshots/` after first deployment.

---

## Architecture

```
┌──────────────────────┐   REST + JWT    ┌──────────────────────┐    PostgREST    ┌──────────────────┐
│  React SPA           │ ──────────────▶ │  FastAPI API         │ ──────────────▶ │  Supabase        │
│  (Vercel / nginx)    │ ◀────────────── │  (Railway / Docker)  │ ◀────────────── │  Postgres + RLS  │
└──────────────────────┘                 └──────────────────────┘                 └──────────────────┘
                                                  │
                             ┌────────────────────┼────────────────────┐
                             ▼                    ▼                    ▼
                    ┌─────────────┐    ┌─────────────────┐   ┌──────────────────┐
                    │  Scraping   │    │  Analysis Layer │   │  Intelligence    │
                    │  Engine     │    │  (6 analyzers)  │   │  Layer (LLM+NLP) │
                    └─────────────┘    └─────────────────┘   └──────────────────┘
```

### Pipeline Stages

```
Input (hashtag / username)
    │
    ├─▶ [Stage 1] Scrape  — Instagram profile + posts + comments (Instaloader)
    │
    ├─▶ [Stage 2] Filter  — Egypt market 4-heuristic scorer
    │
    ├─▶ [Stage 3] Analyze — Engagement · Sentiment · Content DNA · Viral Score
    │
    ├─▶ [Stage 4] Rank    — Brand ranking formula (0.6×engagement + 0.4×frequency)
    │
    ├─▶ [Stage 5] Persist — Brands · Posts · Cache (Supabase Postgres)
    │
    └─▶ [Stage 6] Intelligence — Viral posts · Hooks · Trends · Personas (v2 tables)
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18, Vite 6, TypeScript 5.7, Tailwind CSS 3 |
| **UI System** | Radix UI primitives, lucide-react, sonner |
| **State / Data** | TanStack Query v5, Zustand-free (context) |
| **Routing** | React Router v7 |
| **Forms** | React Hook Form + Zod |
| **Backend** | FastAPI 0.115, Python 3.12, Uvicorn |
| **Validation** | Pydantic v2, pydantic-settings |
| **Auth** | Supabase Auth + JWT verification (python-jose) |
| **Database** | Supabase Postgres, Row-Level Security, PostgREST |
| **Scraping** | Instaloader (async-wrapped) |
| **NLP** | NLTK VADER + Arabic dialect lexicon |
| **LLM** | Swappable provider abstraction (dev/production tiers) |
| **Rate Limiting** | slowapi (per-IP) |
| **Logging** | structlog (JSON in production, pretty in dev) |
| **CI/CD** | GitHub Actions (lint + test + Docker build) |
| **Containers** | Multi-stage Docker (Python 3.12-alpine → nginx-alpine) |
| **Deploy** | Railway (backend) + Vercel (frontend) |

---

## AI Systems

### LLM Abstraction Layer (`llm_client.py`)
The platform uses a provider-agnostic LLM interface with two tiers:
- **Quality tier** — Complex analysis (reverse engineering, persona synthesis)
- **Volume tier** — High-frequency tasks (hook variations, batch summaries)

Swap providers by setting `LLM_PROVIDER` in your environment. No code changes required.

### Viral Scoring Formula
```
viral_score = (engagement_rate / benchmark_er × 40)
            + (likes_normalized × 25)
            + (comments_normalized × 20)
            + (recency_score × 10)
            + (media_type_bonus × 5)
```
Where `benchmark_er` defaults to Egyptian fashion market average (2.5%).

### Egypt Market Filter
| Signal | Weight |
|--------|--------|
| Bio / username contains Egypt keywords | 40% |
| Arabic script presence in captions | 30% |
| Egyptian dialect keyword matches | 20% |
| Location tag | 10% |

Threshold: `0.2` — fail-open to preserve recall.

### Hook Classification (10 Categories)
`curiosity` · `emotional` · `social_proof` · `storytelling` · `urgency`  
`exclusivity` · `transformation` · `question` · `controversy` · `direct`

---

## Quick Start

### Prerequisites
- Node.js 20+
- Python 3.12+
- Docker & Docker Compose (for containerized setup)
- Supabase account (free tier works)

### 1 — Supabase Setup

1. Create a project at [supabase.com](https://supabase.com)
2. Open the **SQL Editor** and run migrations in order:
   ```
   supabase/reset_and_setup.sql   ← base schema + RLS policies
   supabase/v2_migration.sql      ← viral intelligence tables
   supabase/v3_fixes.sql          ← unique constraints + update policies
   ```
3. From **Project Settings → API**, copy:
   - `Project URL` → `SUPABASE_URL` / `VITE_SUPABASE_URL`
   - `anon public` → `SUPABASE_ANON_KEY` / `VITE_SUPABASE_ANON_KEY`
   - `service_role` → `SUPABASE_SERVICE_ROLE_KEY` (backend only — never expose)
   - `JWT Settings → JWT Secret` → `SUPABASE_JWT_SECRET`
4. **Authentication → Email**: enable email signup; disable confirmation emails for local dev.

### 2 — Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
python -c "import nltk; nltk.download('vader_lexicon')"
cp .env.example .env           # fill in your Supabase + LLM keys
uvicorn app.main:app --reload --port 8000
```

Swagger UI: http://localhost:8000/docs

### 3 — Frontend

```bash
cd frontend
npm install
cp .env.example .env           # set VITE_API_URL and Supabase keys
npm run dev
```

App: http://localhost:5173

### 4 — Docker Compose (Full Stack)

```bash
# Copy and fill in both env files first
cp backend/.env.example backend/.env
cp .env.example .env

docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

---

## Environment Variables

### Backend (`backend/.env`)

```env
# Application
APP_NAME=competitor-intel-api
ENVIRONMENT=development        # development | production
LOG_LEVEL=INFO
PORT=8000

# CORS (comma-separated — use exact domains in production)
CORS_ORIGINS=http://localhost:5173,http://localhost:3000

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key    # NEVER expose
SUPABASE_JWT_SECRET=your-jwt-secret

# Instagram (optional — improves rate limits)
INSTAGRAM_USERNAME=
INSTAGRAM_PASSWORD=

# LLM provider: set key(s) for the provider(s) you want to use
LLM_PROVIDER=                  # auto-detected from which key is present
LLM_API_KEY_PRIMARY=           # quality-tier provider key
LLM_API_KEY_SECONDARY=         # volume-tier provider key

# Scraping
RATE_LIMIT_PER_MINUTE=60
HASHTAG_POSTS_LIMIT=50
BRAND_POSTS_LIMIT=20
SCRAPE_MIN_DELAY=2.0
SCRAPE_MAX_DELAY=5.0
CACHE_TTL_HOURS=24
USER_SCRAPE_COOLDOWN_HOURS=24

# Intelligence
REVERSE_ENGINEER_TOP_N=5
TREND_WINDOW_DAYS=14
VIRAL_BENCHMARK_ER=2.5
```

See `backend/.env.example` for full reference.

### Frontend (`frontend/.env`)

```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

> **Security:** Never commit `.env` files. Only commit `.env.example` files with placeholder values.

---

## Deployment

### Backend → Railway

1. Push repo to GitHub
2. [railway.app](https://railway.app) → **New Project → Deploy from GitHub Repo**
3. Set **Root Directory** to `backend`
4. Add environment variables (Variables tab):
   ```
   ENVIRONMENT=production
   CORS_ORIGINS=https://your-app.vercel.app
   SUPABASE_URL=...
   SUPABASE_ANON_KEY=...
   SUPABASE_SERVICE_ROLE_KEY=...
   SUPABASE_JWT_SECRET=...
   ```
5. Railway provides `$PORT` automatically — `railway.json` and `Dockerfile` handle it
6. Verify the `/health` endpoint returns 200

### Frontend → Vercel

1. [vercel.com](https://vercel.com) → **New Project → Import GitHub Repo**
2. Set **Root Directory** to `frontend` — Vercel auto-detects Vite
3. Add environment variables:
   ```
   VITE_API_URL=https://your-railway-app.up.railway.app
   VITE_SUPABASE_URL=...
   VITE_SUPABASE_ANON_KEY=...
   ```
4. Deploy. SPA routing handled by `vercel.json`

### Update CORS

After deploying, update Railway → `CORS_ORIGINS` with your final Vercel domain, then redeploy.

---

## API Reference

All endpoints except `/health` require a Supabase JWT: `Authorization: Bearer <token>`

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Liveness probe |
| `GET` | `/api/auth/me` | Current user profile |
| `POST` | `/api/jobs` | Submit scrape job |
| `GET` | `/api/jobs` | List user's jobs |
| `GET` | `/api/jobs/{id}` | Poll job progress |
| `DELETE` | `/api/jobs/{id}` | Delete job |
| `GET` | `/api/brands/top` | Top brands ranked by viral score |
| `GET` | `/api/brands/market-overview` | Aggregate market stats |
| `GET` | `/api/brands/{username}` | Brand detail + AI insights |
| `GET` | `/api/brands/{username}/posts` | Brand posts |
| `POST` | `/api/competitor` | Start competitor deep analysis |
| `GET` | `/api/competitor` | List analyzed competitors |
| `GET` | `/api/competitor/{username}` | Competitor analysis result |
| `GET` | `/api/viral/gallery` | Viral posts gallery (sortable/filterable) |
| `GET` | `/api/viral/gallery/hook-distribution` | Hook type breakdown |
| `GET` | `/api/viral/hooks` | Hook library |
| `GET` | `/api/viral/hooks/by-type` | Hooks grouped by type |
| `POST` | `/api/viral/hooks/{id}/variations` | Generate AI hook variations |
| `GET` | `/api/trends` | Trend alerts |
| `PATCH` | `/api/trends/{id}/read` | Mark trend read |
| `POST` | `/api/trends/mark-all-read` | Mark all trends read |
| `GET` | `/api/personas` | Audience personas |
| `POST` | `/api/personas/competitor/{username}/extract` | Extract persona (background) |
| `GET` | `/api/collections` | Saved collections |
| `POST` | `/api/collections` | Create collection |
| `POST` | `/api/collections/{id}/items` | Add item to collection |
| `GET` | `/api/niche` | List niche scans |
| `POST` | `/api/niche` | Start niche discovery scan |

Full interactive docs: `<backend-url>/docs`

---

## Folder Structure

```
competitor_intel/
│
├── .github/workflows/
│   ├── backend-ci.yml          # Python lint + test + Docker build
│   └── frontend-ci.yml         # TypeScript check + Vite build + artifact upload
│
├── backend/
│   ├── app/
│   │   ├── core/               config · logging · exceptions · security
│   │   ├── db/
│   │   │   ├── repositories/   brands · competitor · jobs · posts · hooks
│   │   │   │                   viral_posts · trends · personas · collections
│   │   │   │                   niche_scans · cache
│   │   │   └── supabase_client.py
│   │   ├── routers/            auth · brands · competitor · jobs · viral
│   │   │                       trends · personas · collections · niche · health
│   │   ├── schemas/            brands · competitor · jobs · common
│   │   ├── services/
│   │   │   ├── scraping/       instagram_scraper · egypt_filter · mock_data
│   │   │   ├── analysis/       engagement · sentiment · content_dna · hook_extractor
│   │   │   │                   viral_scorer · viral_detector · ranker
│   │   │   ├── intelligence/   persona_extractor · trend_detector · reverse_engineer
│   │   │   ├── insights/       generator (LLM summaries)
│   │   │   ├── llm_client.py   provider-agnostic LLM abstraction
│   │   │   ├── pipeline.py     main scrape orchestration
│   │   │   └── competitor_pipeline.py  competitor deep-analysis
│   │   ├── middleware/         request logging
│   │   ├── dependencies/       auth (JWT validation)
│   │   └── main.py             FastAPI app factory
│   ├── migrations/             SQL schema migrations (001→004)
│   ├── tests/
│   ├── Dockerfile
│   ├── railway.json
│   ├── pyproject.toml          ruff + pytest config
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   └── src/
│       ├── pages/              Dashboard · BrandDetail · Competitor · Jobs
│       │                       ViralGallery · HookLibrary · TrendAlerts
│       │                       Personas · NicheScanner · Collections · Login
│       ├── components/
│       │   ├── ui/             button · card · input · select · badge · progress
│       │   │                   skeleton · score-ring · dialog · table · alert
│       │   ├── brands/         BrandTable · BrandInsights
│       │   ├── jobs/           JobStatusBadge · JobProgressBar
│       │   ├── intelligence/   HookTypeBadge
│       │   └── common/         EmptyState · LoadingSpinner · PageHeader
│       ├── layouts/            AppLayout · AuthLayout
│       ├── hooks/              useAuth · useJobs · useBrands · useCompetitor
│       │                       useIntelligence
│       ├── services/api/       client · brands · jobs · competitor · intelligence
│       ├── context/            AuthContext
│       ├── types/              api · brand · competitor · job
│       └── lib/                utils · constants
│
├── supabase/
│   ├── reset_and_setup.sql     base schema + RLS policies
│   ├── v2_migration.sql        viral intelligence tables
│   └── v3_fixes.sql            unique constraints + update policies
│
├── docker-compose.yml
├── .gitignore
├── .env.example
└── README.md
```

---

## Security

- **No secrets committed** — All credentials loaded from environment variables only
- **Row-Level Security** — Supabase RLS policies enforce per-user data isolation at the database layer
- **JWT Verification** — Server-side JWT validation on every authenticated endpoint
- **Rate Limiting** — `slowapi` enforces per-IP request limits
- **CORS** — Explicit allowlist; wildcard origins disabled in production
- **Service Role Key** — Never exposed to the frontend; backend-only, never logged
- **Security Headers** — `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` via `vercel.json`
- **Scraping Ethics** — Respects public data only; configurable cooldown and delay parameters

---

## Roadmap

### v2 — In Progress
- [ ] Arabic NLP embeddings (AraBERT / CAMeL Tools) for semantic similarity
- [ ] Vector search across hook library (pgvector)
- [ ] Automated trend alerting (webhook / email digest)
- [ ] Post scheduling recommendations based on best-posting-time analysis
- [ ] Brand comparison side-by-side view
- [ ] Export to CSV / PDF reports

### v3 — Planned
- [ ] Multi-platform support (TikTok, Twitter/X)
- [ ] White-label dashboard for agency clients
- [ ] API monetization tier (rate-limited public API)
- [ ] Real-time webhook pipeline (replace polling)
- [ ] Mobile app (React Native)

---

## Contributing

Contributions are welcome! Please read the guidelines below.

```bash
# 1. Fork the repo and clone your fork
git clone https://github.com/your-username/Competitor_Analysis.git
cd Competitor_Analysis

# 2. Create a feature branch
git checkout -b feature/your-feature-name

# 3. Install dependencies and set up both services (see Quick Start)

# 4. Make your changes with tests

# 5. Run checks
cd backend && ruff check app && pytest -v
cd frontend && npm run typecheck && npm run build

# 6. Commit with conventional commit messages
git commit -m "feat: add hook similarity scoring"

# 7. Push and open a Pull Request
git push origin feature/your-feature-name
```

**Commit message convention:** `type(scope): description`  
Types: `feat` · `fix` · `docs` · `refactor` · `test` · `chore`

Please open an issue first for major changes. All PRs require:
- Tests for new backend logic
- TypeScript types for new API responses
- No hardcoded credentials

---

## License

MIT License — see [LICENSE](LICENSE) for full text.

---

## Author

**Fady Atef**  
AI Engineer · Full Stack Engineer · Growth Intelligence Systems

[![GitHub](https://img.shields.io/badge/GitHub-fadyatef772-181717?logo=github)](https://github.com/fadyatef772)

> _Built to give Arabic-market brands the same unfair advantage that Western brands get from enterprise analytics tools — at a fraction of the cost._
