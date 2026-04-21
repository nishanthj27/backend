# VideoForge Local Setup Guide

This guide explains how to run the full project on local machine, including both:
- Local worker mode (full FFmpeg final render)
- Cloud mode (pipeline in backend worker, lightweight output path)

---

## 1. Prerequisites

Install these first:

- Python 3.10 or 3.11
- Node.js 18+
- npm
- FFmpeg (must include `ffmpeg` and `ffprobe` in PATH)
- Supabase project
- Upstash Redis database
- Groq API key
- Google API key(s) for TTS
- Pexels API key
- Cloudinary account

Optional but recommended:
- Git Bash or PowerShell 7

---

## 2. Project Structure (services to run)

You will run these processes in parallel:

1. Backend API (FastAPI)
2. Frontend (Next.js)
3. Celery worker (Windows-safe command)
4. Local worker (only for local_worker mode jobs)

---

## 3. Environment Files

### Backend env

File: `backend/.env`

Required keys:
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `SUPABASE_SERVICE_KEY`
- `REDIS_URL`
- `GROQ_API_KEY`
- `GOOGLE_API_KEY_1` (and optional `_2`, `_3`)
- `PEXELS_API_KEY`
- `CLOUDINARY_CLOUD_NAME`
- `CLOUDINARY_API_KEY`
- `CLOUDINARY_API_SECRET`

Recommended values:
- `APP_ENV=development`
- `ALLOWED_ORIGINS=["http://localhost:3000"]` (you can add more)
- `CELERY_RESULT_BACKEND=` (leave empty to fallback to `REDIS_URL`)

Important:
- Do not put inline comments after values on the same line.

### Frontend env

File: `frontend/.env.local`

Set:
- `NEXT_PUBLIC_SUPABASE_URL=<your_supabase_url>`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY=<your_supabase_anon_key>`
- `NEXT_PUBLIC_API_URL=http://localhost:8000`

### Local worker env

File: `worker/.env`

Fastest way:
- Copy `backend/.env` to `worker/.env`

---

## 4. One-Time Database Setup

Run SQL migration in Supabase SQL Editor:

- `supabase/migrations/001_initial.sql`

This creates tables, policies, and realtime configuration.

---

## 5. Install Dependencies

### Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Frontend

```powershell
cd frontend
npm install
```

### Local Worker

```powershell
cd worker
python -m pip install -r requirements.txt
```

---

## 6. Start Services (exact order)

Open separate terminals.

### Terminal A: Backend API

```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Health check:
- http://localhost:8000/health
- http://localhost:8000/api/docs

### Terminal B: Celery Worker (Windows-safe)

Use `solo` pool on Windows.

```powershell
cd backend
.\venv\Scripts\python.exe -m celery -A app.workers.celery_app worker -P solo --loglevel=info --queues pipeline,cloud --concurrency 1 --hostname win-solo@%h
```

### Terminal C: Frontend

```powershell
cd frontend
npm run dev
```

App URL:
- http://localhost:3000

### Terminal D: Local Worker (only for local_worker mode)

```powershell
cd worker
python local_worker.py
```

---

## 7. How to Use Local Worker Mode

1. Open app: http://localhost:3000
2. Sign up or login
3. Create a job in `/jobs/new`
4. Choose `Local worker mode`
5. Flow:
   - Celery does script, audio, keywords, pexels fetch
   - Job moves to `awaiting_local_worker`
   - `worker/local_worker.py` picks it up
   - FFmpeg renders final MP4
   - Uploads final video to Cloudinary
   - Job status becomes `completed`

---

## 8. How to Use Cloud Mode

1. Create a job in `/jobs/new`
2. Choose `Cloud mode`
3. Celery handles pipeline and cloud uploads

Note:
- Cloud mode in current implementation is lightweight and not identical to full FFmpeg local final stitching.

---

## 9. Common Issues and Fixes

### Celery stuck or `PermissionError [WinError 5]`

Cause: prefork pool on Windows.

Fix:
- Run Celery with `-P solo` command shown above.

### `rediss:// URL must have ssl_cert_reqs`

Fix:
- Keep `REDIS_URL` set correctly.
- Leave `CELERY_RESULT_BACKEND=` empty.
- Restart backend and worker.

### `Upload preset not found` in local worker

Fix:
- Confirm Cloudinary credentials in `worker/.env`.
- Restart `worker/local_worker.py` after latest code updates.

### `/login` 404 in frontend

Fix:
- Restart frontend dev server
- Hard refresh browser (Ctrl+F5)

### Supabase `Failed to fetch` auth refresh in browser

Fix:
- Hard refresh
- Sign out and sign in again
- Clear site data for localhost if stale session exists

---

## 10. Quick Run Checklist

Before testing job creation, confirm:

- Backend running on :8000
- Frontend running on :3000
- Celery worker running with `-P solo`
- Local worker running (for local_worker mode)
- Supabase migration applied
- All env keys present in backend and worker env files
- FFmpeg available in PATH

---

## 11. Recommended Dev Workflow

1. Start Backend
2. Start Celery (`solo`)
3. Start Frontend
4. Start Local Worker
5. Create job in local_worker mode
6. Watch logs in Celery + local worker + job detail page

If a job fails, copy traceback and fix before creating many new jobs.

---

## 12. Security Note

If secrets were ever printed in logs or shared, rotate them immediately:
- Supabase service key
- Redis URL token/password
- Groq key
- Google keys
- Cloudinary secret
- Pexels key
