-- ============================================================
-- VideoForge — Supabase Migration 001: Initial Schema
-- Run in Supabase SQL Editor
-- ============================================================

-- ── Extensions ────────────────────────────────────────────────
create extension if not exists "uuid-ossp";
create extension if not exists "pgcrypto";

-- ── Jobs table ────────────────────────────────────────────────
create table if not exists public.jobs (
  id                uuid         primary key default gen_random_uuid(),
  user_id           uuid         not null references auth.users(id) on delete cascade,

  -- Input
  subject           text         not null,
  medium            text         not null,
  custom_script     text,
  topic_hints       text,
  mode              text         not null default 'cloud',  -- cloud | local_worker
  voice_name        text         not null default 'Puck',
  language          text         not null default 'Tamil',

  -- AI outputs
  generated_script  text,
  seo_title         text,
  seo_description   text,
  seo_tags          text[]       default '{}',

  -- Media
  audio_url         text,
  video_url         text,
  thumbnail_url     text,

  -- Pipeline
  status            text         not null default 'pending',
  -- pending | processing | awaiting_local_worker | completed | failed
  celery_task_id    text,
  error_message     text,
  processing_steps  jsonb        default '[]'::jsonb,
  scenes_data       jsonb,       -- used for local_worker handoff

  -- Timestamps
  created_at        timestamptz  not null default now(),
  updated_at        timestamptz  not null default now()
);

-- Auto-update updated_at
create or replace function public.set_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger jobs_updated_at
  before update on public.jobs
  for each row execute function public.set_updated_at();

-- ── Row-level security (RLS) ────────────────────────────────────
alter table public.jobs enable row level security;

create policy "Users see own jobs"
  on public.jobs for select
  using (auth.uid() = user_id);

create policy "Users create own jobs"
  on public.jobs for insert
  with check (auth.uid() = user_id);

create policy "Users update own jobs"
  on public.jobs for update
  using (auth.uid() = user_id);

create policy "Users delete own jobs"
  on public.jobs for delete
  using (auth.uid() = user_id);

-- ── Usage logs ─────────────────────────────────────────────────
create table if not exists public.usage_logs (
  id         uuid         primary key default gen_random_uuid(),
  user_id    uuid         references auth.users(id) on delete cascade,
  job_id     uuid         references public.jobs(id) on delete set null,
  action     text         not null,
  metadata   jsonb        default '{}'::jsonb,
  created_at timestamptz  not null default now()
);

alter table public.usage_logs enable row level security;

create policy "Users see own logs"
  on public.usage_logs for select
  using (auth.uid() = user_id);

-- ── Indexes ────────────────────────────────────────────────────
create index if not exists jobs_user_id_idx    on public.jobs(user_id);
create index if not exists jobs_status_idx     on public.jobs(status);
create index if not exists jobs_created_at_idx on public.jobs(created_at desc);
create index if not exists logs_user_id_idx    on public.usage_logs(user_id);

-- ── Realtime (enable so frontend can subscribe) ─────────────────
alter publication supabase_realtime add table public.jobs;

-- Done!
select 'Migration 001 applied ✅' as result;
