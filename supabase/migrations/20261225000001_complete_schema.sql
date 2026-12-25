-- =============================================================================
-- Prompt-to-Circuit AI — Complete Schema Migration (Additive Only)
-- Safe to run on existing databases: does NOT drop or overwrite existing data.
-- Run in Supabase SQL Editor or via `supabase db push`
-- =============================================================================

create extension if not exists "pgcrypto";

-- Board pin definitions (public read)
create table if not exists public.board_pins (
  id text primary key default gen_random_uuid()::text,
  board_id text not null references public.boards(id) on delete cascade,
  pin_name text not null,
  pin_type text not null,
  capabilities jsonb not null default '[]'::jsonb,
  voltage double precision not null default 5.0,
  max_current_ma double precision not null default 20.0,
  unique(board_id, pin_name)
);
create index if not exists idx_board_pins_board_id on public.board_pins(board_id);

-- Background generation / compile / sim jobs
create table if not exists public.project_jobs (
  id text primary key default gen_random_uuid()::text,
  project_id text not null references public.projects(id) on delete cascade,
  job_type text not null default 'generate',
  status text not null default 'queued',
  current_stage text not null default 'queued',
  progress integer not null default 0,
  cancel_requested boolean not null default false,
  error_message text,
  started_at timestamptz,
  finished_at timestamptz,
  created_at timestamptz not null default now()
);
create index if not exists idx_project_jobs_project_id on public.project_jobs(project_id);
create index if not exists idx_project_jobs_status on public.project_jobs(status);

-- Real-time pipeline events (streamed via /events SSE)
create table if not exists public.project_events (
  id bigserial primary key,
  project_id text not null references public.projects(id) on delete cascade,
  job_id text,
  stage text not null,
  level text not null default 'info',
  message text not null,
  payload jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists idx_project_events_project_id on public.project_events(project_id);
create index if not exists idx_project_events_project_id_id on public.project_events(project_id, id);

-- Generated project artifact references (files live in private Supabase Storage)
create table if not exists public.project_artifacts (
  id text primary key default gen_random_uuid()::text,
  project_id text not null references public.projects(id) on delete cascade,
  version_number integer not null,
  artifact_type text not null,
  path_key text not null,
  content_type text not null default 'text/plain',
  size_bytes integer not null default 0,
  metadata_json jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists idx_project_artifacts_project_id on public.project_artifacts(project_id);
create index if not exists idx_project_artifacts_type on public.project_artifacts(artifact_type);

-- Internal AI provider logs (backend service-role only)
create table if not exists public.ai_provider_logs (
  id text primary key default gen_random_uuid()::text,
  project_id text,
  task text not null,
  provider text not null,
  model text not null,
  status text not null,
  latency_ms integer not null default 0,
  prompt_tokens integer not null default 0,
  completion_tokens integer not null default 0,
  error_message text,
  created_at timestamptz not null default now()
);
create index if not exists idx_ai_provider_logs_project_id on public.ai_provider_logs(project_id);

-- Encrypted + SHA-256 hashed per-user LLM API keys
create table if not exists public.user_api_keys (
  id text primary key default gen_random_uuid()::text,
  user_id uuid not null references public.profiles(id) on delete cascade,
  provider text not null,
  encrypted_key text not null,
  key_hash text not null,
  masked_preview text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique(user_id, provider)
);
create index if not exists idx_user_api_keys_user_id on public.user_api_keys(user_id);

-- Track compiled HEX binary path in private Supabase Storage
alter table public.firmware_artifacts
  add column if not exists compiled_hex_key text;

-- Enable Row Level Security (RLS) on all new tables
alter table public.board_pins enable row level security;
alter table public.project_jobs enable row level security;
alter table public.project_events enable row level security;
alter table public.project_artifacts enable row level security;
alter table public.ai_provider_logs enable row level security;
alter table public.user_api_keys enable row level security;

-- Drop-free idempotent policy creation
do $$
begin
  if not exists (
    select 1 from pg_policies where schemaname = 'public' and tablename = 'board_pins' and policyname = 'Public read board_pins'
  ) then
    create policy "Public read board_pins" on public.board_pins for select using (true);
  end if;

  if not exists (
    select 1 from pg_policies where schemaname = 'public' and tablename = 'project_jobs' and policyname = 'Users manage own jobs'
  ) then
    create policy "Users manage own jobs" on public.project_jobs
      for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));
  end if;

  if not exists (
    select 1 from pg_policies where schemaname = 'public' and tablename = 'project_events' and policyname = 'Users manage own events'
  ) then
    create policy "Users manage own events" on public.project_events
      for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));
  end if;

  if not exists (
    select 1 from pg_policies where schemaname = 'public' and tablename = 'project_artifacts' and policyname = 'Users manage own artifacts'
  ) then
    create policy "Users manage own artifacts" on public.project_artifacts
      for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));
  end if;

  if not exists (
    select 1 from pg_policies where schemaname = 'public' and tablename = 'user_api_keys' and policyname = 'Users manage own api keys'
  ) then
    create policy "Users manage own api keys" on public.user_api_keys
      for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
  end if;
end $$;

-- NOTE: ai_provider_logs intentionally has RLS enabled with NO client policies
-- so only the backend service role can read/write internal AI logs.
