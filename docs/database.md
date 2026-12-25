# Database Schema & Migration Strategy

## Migration Strategy

- **Supabase PostgreSQL**: Authoritative SQL migration in `supabase/migrations/20260101000000_initial_schema.sql` with Row Level Security (RLS) policies enabled on all private tables, plus `supabase/seed.sql`.
- **SQLAlchemy 2.x + Alembic**: Located in `backend/alembic/versions/0001_initial_schema.py` for running directly against PostgreSQL or local SQLite development fallback.

Both define the same normalized schema:

### Identity
- `profiles` — user profile metadata tied to auth user id.

### Projects & Versioning
- `projects` — project metadata, status lifecycle, current version number, board target.
- `project_versions` — immutable HPS snapshots, change summaries, validation status.
- `project_jobs` — background pipeline/compile/simulation/export job records.
- `project_events` — ordered execution log events for SSE and logs panel.

### Verified Hardware Catalogue
- `boards`, `board_pins`
- `components`, `component_variants`, `component_pins`
- `component_models` (SPICE model availability & content)
- `component_datasheets` (verified URLs)

### Generated Engineering Data
- `hardware_specifications` — versioned HPS JSON.
- `circuit_connections` — normalized pin-to-pin connections.
- `circuit_netlists` — structured netlists and KiCad/SPICE representations.
- `validation_reports` — deterministic ERC checks and severity levels.
- `firmware_artifacts` — generated `.ino`, required libraries, compilation reports.
- `simulation_runs`, `simulation_measurements` — ngspice runs, honest statuses, time-series points.
- `project_artifacts` — stored files (SVG, KiCad, PDF, etc.).
- `project_exports` — generated ZIP archives and download records.

### AI Observability
- `ai_provider_logs` — provider attempts, fallbacks, latencies, error classes.
- `ai_generation_logs` — stage prompt/response metadata (never exposed publicly).
- `ai_usage_records` — token usage per provider/model/task.
