-- =============================================================================
-- Prompt-to-Circuit AI — Supabase PostgreSQL Initial Schema + RLS Policies
-- Run in Supabase SQL Editor or via `supabase db push`
-- =============================================================================

create extension if not exists "pgcrypto";

-- Profiles (linked to auth.users)
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text unique not null,
  full_name text not null default '',
  preferences jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Hardware Catalogue (public read)
create table if not exists public.boards (
  id text primary key,
  name text not null,
  platform text not null default 'arduino',
  fqbn text not null,
  mcu text not null,
  operating_voltage double precision not null,
  logic_voltage double precision not null,
  max_pin_current_ma double precision not null,
  recommended_pin_current_ma double precision not null,
  max_5v_rail_ma double precision not null,
  max_3v3_rail_ma double precision not null,
  kicad_symbol text,
  kicad_footprint text,
  datasheet_url text,
  verification_status text not null default 'verified',
  last_verified text not null default '2025-01-15',
  metadata_json jsonb not null default '{}'::jsonb
);

create table if not exists public.components (
  id text primary key,
  name text not null,
  category text not null,
  manufacturer text not null,
  model_number text not null,
  description text not null default '',
  operating_voltage_min double precision not null,
  operating_voltage_max double precision not null,
  nominal_voltage double precision not null,
  typical_current_ma double precision not null,
  max_current_ma double precision not null,
  interface_type text not null default 'digital',
  kicad_symbol text,
  kicad_footprint text,
  datasheet_url text,
  simulation_support text not null default 'unsupported',
  simulation_notes text not null default '',
  verification_status text not null default 'verified',
  last_verified text not null default '2025-01-15',
  requires_driver boolean not null default false,
  required_libraries jsonb not null default '[]'::jsonb,
  pins_json jsonb not null default '[]'::jsonb,
  extra_json jsonb not null default '{}'::jsonb
);

-- Projects
create table if not exists public.projects (
  id text primary key default gen_random_uuid()::text,
  user_id uuid not null references public.profiles(id) on delete cascade,
  name text not null,
  description text not null default '',
  original_prompt text not null,
  platform text not null default 'arduino',
  board_id text not null default 'arduino_uno_r3',
  status text not null default 'draft',
  current_version integer not null default 1,
  clarification_questions jsonb not null default '[]'::jsonb,
  clarification_answers jsonb not null default '{}'::jsonb,
  preferences jsonb not null default '{}'::jsonb,
  last_error text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.project_versions (
  id text primary key default gen_random_uuid()::text,
  project_id text not null references public.projects(id) on delete cascade,
  version_number integer not null,
  change_summary text not null default 'Initial version',
  hps_json jsonb not null default '{}'::jsonb,
  validation_status text not null default 'pending',
  created_by text not null default '',
  created_at timestamptz not null default now(),
  unique(project_id, version_number)
);

create table if not exists public.hardware_specifications (
  id text primary key default gen_random_uuid()::text,
  project_id text not null references public.projects(id) on delete cascade,
  version_number integer not null,
  schema_version text not null default '1.0',
  hps_json jsonb not null,
  created_at timestamptz not null default now()
);

create table if not exists public.validation_reports (
  id text primary key default gen_random_uuid()::text,
  project_id text not null references public.projects(id) on delete cascade,
  version_number integer not null,
  status text not null,
  checks_json jsonb not null default '[]'::jsonb,
  summary_json jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.firmware_artifacts (
  id text primary key default gen_random_uuid()::text,
  project_id text not null references public.projects(id) on delete cascade,
  version_number integer not null,
  board_fqbn text not null,
  filename text not null default 'main.ino',
  source_code text not null,
  libraries_json jsonb not null default '[]'::jsonb,
  compile_status text not null default 'not_compiled',
  compiler_output text not null default '',
  binary_path text,
  created_at timestamptz not null default now()
);

create table if not exists public.simulation_runs (
  id text primary key default gen_random_uuid()::text,
  project_id text not null references public.projects(id) on delete cascade,
  version_number integer not null,
  engine text not null default 'ngspice',
  status text not null,
  config_json jsonb not null default '{}'::jsonb,
  spice_netlist text not null default '',
  measurements_json jsonb not null default '{}'::jsonb,
  waveforms_json jsonb not null default '[]'::jsonb,
  limitations_json jsonb not null default '[]'::jsonb,
  logs text not null default '',
  duration_ms integer,
  created_at timestamptz not null default now()
);

create table if not exists public.project_exports (
  id text primary key default gen_random_uuid()::text,
  project_id text not null references public.projects(id) on delete cascade,
  version_number integer not null,
  filename text not null,
  storage_key text not null,
  size_bytes integer not null default 0,
  included_files_json jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.assistant_messages (
  id text primary key default gen_random_uuid()::text,
  project_id text not null references public.projects(id) on delete cascade,
  role text not null,
  content text not null,
  changes_summary text,
  new_version_number integer,
  provider text,
  model text,
  created_at timestamptz not null default now()
);

-- Enable Row Level Security (RLS)
alter table public.profiles enable row level security;
alter table public.boards enable row level security;
alter table public.components enable row level security;
alter table public.projects enable row level security;
alter table public.project_versions enable row level security;
alter table public.hardware_specifications enable row level security;
alter table public.validation_reports enable row level security;
alter table public.firmware_artifacts enable row level security;
alter table public.simulation_runs enable row level security;
alter table public.project_exports enable row level security;
alter table public.assistant_messages enable row level security;

-- Public catalogue read policies
create policy "Public read boards" on public.boards for select using (true);
create policy "Public read components" on public.components for select using (true);

-- User-isolated policies
create policy "Users manage own profile" on public.profiles
  for all using (auth.uid() = id) with check (auth.uid() = id);

create policy "Users manage own projects" on public.projects
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "Users manage own versions" on public.project_versions
  for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));

create policy "Users manage own hps" on public.hardware_specifications
  for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));

create policy "Users manage own validation" on public.validation_reports
  for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));

create policy "Users manage own firmware" on public.firmware_artifacts
  for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));

create policy "Users manage own simulations" on public.simulation_runs
  for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));

create policy "Users manage own exports" on public.project_exports
  for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));

create policy "Users manage own assistant messages" on public.assistant_messages
  for all using (exists (select 1 from public.projects p where p.id = project_id and p.user_id = auth.uid()));
