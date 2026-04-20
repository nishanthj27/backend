# 🎬 VideoForge — AI-Powered YouTube Video Generation SaaS

> **Script → Audio → B-roll → Final MP4, fully automated.**  
> Built to demonstrate production-grade full-stack engineering for US remote job applications.

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-14-black?style=flat-square&logo=next.js)](https://nextjs.org)
[![Supabase](https://img.shields.io/badge/Supabase-Auth+DB-3ECF8E?style=flat-square&logo=supabase)](https://supabase.com)
[![Celery](https://img.shields.io/badge/Celery-5.4-37B24D?style=flat-square)](https://docs.celeryq.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)

---

## 📐 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                          FRONTEND (Vercel)                           │
│              Next.js 14 · TypeScript · Tailwind · SWR               │
│   Landing · Auth · Dashboard · Job creation · Live progress view     │
└─────────────────────────────┬───────────────────────────────────────┘
                              │  HTTPS / REST
┌─────────────────────────────▼───────────────────────────────────────┐
│                       BACKEND API (Render.com)                       │
│              FastAPI · Pydantic · JWT via Supabase                   │
│   /auth/me   /jobs (CRUD)   /videos/generate-*                       │
└──────────────┬──────────────────────────────┬───────────────────────┘
               │ Enqueue task                 │ Validate JWT
┌──────────────▼──────────┐      ┌────────────▼──────────────────────┐
│   Celery Worker         │      │   Supabase                         │
│   (Render free tier)    │      │   PostgreSQL + Auth + Realtime     │
│                         │      │   Row-level security               │
│  1. Groq LLM script     │      └────────────────────────────────────┘
│  2. Gemini TTS audio    │
│  3. Pexels video fetch  │      ┌────────────────────────────────────┐
│  4. Cloudinary upload   │      │   Upstash Redis (free)             │
│  5. Groq SEO metadata   │      │   Celery broker + result backend   │
└──────────────┬──────────┘      └────────────────────────────────────┘
               │ status=awaiting_local_worker (optional)
┌──────────────▼──────────────────────────────────────────────────────┐
│              LOCAL WORKER (your machine)                             │
│   FFmpeg · Whisper · Full HD rendering                               │
│   Polls Supabase → renders → uploads to Cloudinary → marks done     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Key Engineering Decisions (For Interviewers)

| Concern | Decision | Why |
|---|---|---|
| LLM inference | **Groq** (LLaMA 3.1 8B) | Free tier, 500 tokens/sec, no GPU needed on server |
| TTS | **Gemini 2.5 Flash** + edge-tts fallback | Multi-key round-robin; zero cost; fallback = 100% uptime |
| Task queue | **Celery + Upstash Redis** | Decouples API from heavy work; retry logic; step-level logging |
| Auth | **Supabase JWT** | Handles social login, email, MFA; RLS enforces data isolation |
| Video storage | **Cloudinary** | CDN delivery; on-the-fly transforms; 25 GB free |
| Heavy FFmpeg | **Local worker mode** | Free Render tier (0.1 CPU) can't run FFmpeg — offload to user |
| Realtime UI | **Supabase Realtime** | Postgres change events pushed to browser; no polling needed |
| DB security | **Row-Level Security** | Users can only read/write their own jobs — enforced at DB layer |

---

## 📂 Project Structure

```
videoforge/
├── backend/                    # FastAPI application
│   ├── app/
│   │   ├── main.py             # App entrypoint, CORS, middleware
│   │   ├── core/
│   │   │   ├── config.py       # Pydantic settings (all env vars)
│   │   │   ├── database.py     # Supabase client + job helpers
│   │   │   └── logging_config.py
│   │   ├── api/
│   │   │   ├── deps.py         # JWT auth dependency
│   │   │   └── routes/
│   │   │       ├── auth.py     # /auth/me, /auth/usage
│   │   │       ├── jobs.py     # Job CRUD + queue trigger
│   │   │       └── videos.py   # AI generation endpoints
│   │   ├── services/
│   │   │   ├── ai_service.py   # Groq LLM: script, SEO, keywords
│   │   │   ├── tts_service.py  # Gemini TTS + edge-tts fallback
│   │   │   ├── storage_service.py  # Cloudinary upload/transform
│   │   │   └── pexels_service.py   # Stock video search + download
│   │   └── workers/
│   │       ├── celery_app.py   # Celery + Upstash Redis config
│   │       └── tasks.py        # Full pipeline Celery task
│   ├── requirements.txt
│   ├── Procfile
│   └── .env.example
│
├── worker/                     # Local FFmpeg worker
│   ├── local_worker.py         # Poll → render → upload → done
│   └── requirements.txt
│
├── frontend/                   # Next.js 14 app
│   ├── app/
│   │   ├── page.tsx            # Landing / marketing
│   │   ├── layout.tsx          # Root layout
│   │   ├── globals.css         # Design tokens + utilities
│   │   ├── (auth)/
│   │   │   ├── login/page.tsx
│   │   │   └── signup/page.tsx
│   │   ├── dashboard/
│   │   │   ├── layout.tsx      # Sidebar nav + auth gate
│   │   │   └── page.tsx        # Stats overview + recent jobs
│   │   ├── jobs/
│   │   │   ├── page.tsx        # Jobs list
│   │   │   ├── new/page.tsx    # Create job + AI script preview
│   │   │   └── [id]/page.tsx   # Job detail + live pipeline steps
│   │   └── settings/page.tsx
│   ├── lib/
│   │   ├── api.ts              # Axios client + all API calls
│   │   ├── supabase.ts         # Browser Supabase client
│   │   └── store.ts            # Zustand auth store
│   ├── package.json
│   └── .env.example
│
├── supabase/
│   └── migrations/
│       └── 001_initial.sql     # Jobs + usage_logs + RLS policies
│
├── render.yaml                 # One-click Render.com deploy
└── .gitignore
```

---

## ⚙️ Setup Instructions

### Prerequisites

- **Node.js** 18+ and **npm**
- **Python** 3.11+
- **FFmpeg** (for local worker only) — [download](https://ffmpeg.org/download.html)
- Accounts on: **Supabase**, **Groq**, **Cloudinary**, **Pexels**, **Upstash** (all free)

---

### Step 1 — Supabase Setup

1. Create a project at [supabase.com](https://supabase.com)
2. Go to **SQL Editor** and run the entire contents of `supabase/migrations/001_initial.sql`
3. Go to **Settings → API** and copy:
   - `Project URL` → `SUPABASE_URL`
   - `anon / public` key → `SUPABASE_ANON_KEY`
   - `service_role` key → `SUPABASE_SERVICE_KEY`
4. Go to **Authentication → URL Configuration** and add your frontend URL to **Redirect URLs**:
   - `http://localhost:3000/**`
   - `https://your-app.vercel.app/**`

---

### Step 2 — Get Free API Keys

| Service | URL | What you need |
|---|---|---|
| **Groq** | [console.groq.com/keys](https://console.groq.com/keys) | API key |
| **Google Gemini** | [aistudio.google.com](https://aistudio.google.com/) | API key (free 50 req/day) |
| **Pexels** | [pexels.com/api](https://www.pexels.com/api/) | API key |
| **Cloudinary** | [cloudinary.com/console](https://cloudinary.com/console) | Cloud name + API key + secret |
| **Upstash Redis** | [console.upstash.com](https://console.upstash.com) | Redis URL (starts with `rediss://`) |

---

### Step 3 — Backend Setup

```bash
cd backend

# 1. Create and activate virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# → Open .env and fill in all values

# 4. Start the API server
uvicorn app.main:app --reload --port 8000
# API docs: http://localhost:8000/api/docs

# 5. Start the Celery worker (separate terminal)
celery -A app.workers.celery_app worker --loglevel=info --queues pipeline,cloud --concurrency 2
```

---

### Step 4 — Frontend Setup

```bash
cd frontend

# 1. Install dependencies
npm install

# 2. Configure environment
cp .env.example .env.local
# Edit .env.local:
#   NEXT_PUBLIC_SUPABASE_URL=<your supabase url>
#   NEXT_PUBLIC_SUPABASE_ANON_KEY=<your anon key>
#   NEXT_PUBLIC_API_URL=http://localhost:8000

# 3. Start dev server
npm run dev
# App: http://localhost:3000
```

---

### Step 5 — Local Worker (Optional, for full FFmpeg rendering)

```bash
cd worker

# 1. Install dependencies
pip install -r requirements.txt

# 2. Make sure FFmpeg is installed
ffmpeg -version

# 3. Copy backend .env to worker directory
cp ../backend/.env .env

# 4. Start the worker (polls for jobs every 15 seconds)
python local_worker.py
```

To use local worker mode, select **"💻 Local worker mode"** when creating a job. The job will be queued with `status=awaiting_local_worker`, and your local worker will pick it up, render with FFmpeg, and upload the final video to Cloudinary.

---

## 🌐 Deployment

### Frontend → Vercel (Free)

```bash
# Option A: Vercel CLI
npm install -g vercel
cd frontend
vercel

# Option B: GitHub integration
# Push to GitHub → go to vercel.com → "Import Project"
# Set environment variables in Vercel dashboard:
#   NEXT_PUBLIC_SUPABASE_URL
#   NEXT_PUBLIC_SUPABASE_ANON_KEY
#   NEXT_PUBLIC_API_URL  (your Render backend URL)
```

### Backend → Render.com (Free)

**Option A: render.yaml (one-click)**
1. Push repo to GitHub
2. Go to [render.com](https://render.com) → **New → Blueprint**
3. Connect your repo — Render auto-reads `render.yaml`
4. Fill in environment variables in the Render dashboard

**Option B: Manual**
1. New **Web Service** → connect GitHub repo
2. Root directory: `backend`
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
5. Add all env vars from `backend/.env.example`

> ⚠️ **Render free tier limitation**: 0.1 CPU, 512MB RAM. The API and Celery worker for cloud-mode jobs (Groq + TTS + Pexels + Cloudinary) work fine. FFmpeg rendering is offloaded to the local worker.

---

## 🔄 Pipeline Flow

### Cloud Mode (API + Celery worker on Render)

```
User submits job
    → FastAPI creates DB record, enqueues Celery task
    → Celery worker runs:
        [1] Groq LLaMA generates script
        [2] Gemini TTS generates audio WAV
        [3] Audio uploaded to Cloudinary
        [4] Groq LLM extracts visual keywords per chunk
        [5] Pexels API fetches + downloads matching video clips
        [6] Clips uploaded to Cloudinary
        [7] Groq LLM generates SEO title/tags/description
        [8] Job marked "completed"
    → Frontend polls via Supabase Realtime (no interval polling)
```

### Local Worker Mode (Full FFmpeg on your machine)

```
Cloud mode runs steps 1-5 above, then:
    [6] Job status set to "awaiting_local_worker"
    → local_worker.py polls Supabase every 15s
    → Picks up job, downloads audio from Cloudinary
    → Runs FFmpeg to render each clip (GPU if NVENC available)
    → Merges all clips + audio into final 1920×1080 MP4
    → Uploads to Cloudinary
    → Job marked "completed"
```

---

## 🧠 AI Capabilities

All powered by **Groq LLaMA 3.1** (free tier, ~500 tokens/sec):

| Endpoint | Function |
|---|---|
| `POST /videos/generate-script` | Full YouTube script in Tamil/English/Tanglish |
| `POST /videos/generate-seo` | Title (≤70 chars), 300-word description, 15 tags |
| `POST /videos/generate-thumbnail` | Text layout + color scheme + emoji for thumbnail |
| `POST /videos/generate-variations` | 1–5 script variations for A/B testing |
| Internal (pipeline) | Batch keyword extraction for stock video search |

---

## 🔒 Security

- **Row-Level Security** — all DB queries enforce `auth.uid() = user_id`
- **Supabase JWT** — every API request validated server-side; no secrets on client
- **Service role key** — only used server-side (Celery worker + FastAPI); never exposed to browser
- **Rate limiting** — max 5 concurrent jobs per free user enforced at API layer
- **Env vars** — zero secrets in code; all via `.env` / Render env dashboard

---

## 📊 Free Tier Limits Summary

| Service | Free Allowance | VideoForge Usage |
|---|---|---|
| Groq | 14,400 req/day, 6,000 tok/min | ~10 req per job |
| Gemini TTS | 50 req/day (Flash) | 1 req per job |
| Pexels | 200 req/hr, 20,000/month | ~5–10 req per job |
| Cloudinary | 25 GB storage, 25 GB BW | ~50MB per job |
| Supabase | 500MB DB, 1GB storage | Minimal |
| Upstash Redis | 10,000 commands/day | ~20 commands per job |
| Render API | 750 hr/month (free web) | Sufficient for demo |
| Vercel | Unlimited (hobby plan) | ✅ |

---

## 🛠 Developer Notes

### Running tests

```bash
cd backend
pip install pytest httpx
pytest tests/ -v
```

### API Documentation

- Swagger UI: `http://localhost:8000/api/docs`
- ReDoc:       `http://localhost:8000/api/redoc`

### Celery monitoring (Flower)

```bash
pip install flower
celery -A app.workers.celery_app flower --port=5555
# http://localhost:5555
```

### Add a new pipeline step

1. Add the step logic in `backend/app/workers/tasks.py`
2. Call `_step_log(job_id, "step_name", "started")` / `"done"` / `"failed"`
3. The frontend automatically renders new steps via the `processing_steps` JSONB array

---

## 🔥 What This Demonstrates (For Hiring Managers)

This project shows competence across the full modern SaaS stack:

- **Backend**: FastAPI + Pydantic v2, async services, dependency injection, JWT auth, global error handling
- **Database**: PostgreSQL via Supabase, row-level security, indexed queries, Realtime subscriptions
- **Queue system**: Celery with Redis broker, task routing, retry logic, per-step progress logging
- **AI integration**: Groq LLaMA (LLM), Gemini (TTS), multi-key fallback, structured JSON output
- **Frontend**: Next.js 14 App Router, TypeScript, SWR data fetching, Zustand state, Supabase Realtime
- **Infrastructure**: Two deployment modes for free-tier constraints, Cloudinary CDN, render.yaml IaC
- **Engineering depth**: Async processing, retry mechanisms, graceful degradation, structured logging

---

## 📝 License

MIT — use freely, build something great.

---

## 🙌 Credits

Built on top of the original automation pipeline by the repo author, upgraded to a production SaaS system.

- [FastAPI](https://fastapi.tiangolo.com) · [Next.js](https://nextjs.org) · [Supabase](https://supabase.com) · [Groq](https://groq.com) · [Cloudinary](https://cloudinary.com) · [Pexels](https://pexels.com) · [Upstash](https://upstash.com) · [Celery](https://docs.celeryq.dev)
