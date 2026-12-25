# API Reference (v1)

Base prefix: `/api/v1`

## System
- `GET /system/health` — Live service health and availability of external tools (`arduino-cli`, `ngspice`, `kicad-cli`, Groq, NVIDIA, Supabase, Redis).

## Auth / Profile
- `POST /auth/register` — Local dev registration (when `AUTH_MODE=local`).
- `POST /auth/login` — Local dev login returning JWT.
- `GET /profile` — Current authenticated user profile.
- `PATCH /profile` — Update user display name / preferences.

## Projects
- `POST /projects` — Create a new project.
- `GET /projects` — List user's projects (search & status filter).
- `GET /projects/{project_id}` — Get full project summary.
- `PATCH /projects/{project_id}` — Update metadata.
- `DELETE /projects/{project_id}` — Delete project and owned records.

## Generation Pipeline
- `POST /projects/{project_id}/generate` — Start full or partial generation pipeline.
- `GET /projects/{project_id}/status` — Current status, active job, stage progress, and logs.
- `GET /projects/{project_id}/events` — Server-Sent Events stream for live generation logs.
- `POST /projects/{project_id}/cancel` — Cancel an active generation job.
- `POST /projects/{project_id}/clarifications` — Submit answers to missing requirement questions and resume.

## Engineering Artifacts
- `GET /projects/{project_id}/circuit` — HPS, schematic SVG, KiCad source metadata, and components.
- `GET /projects/{project_id}/netlist` — Structured netlist + KiCad netlist text.
- `GET /projects/{project_id}/wiring` — React Flow nodes/edges + exact connection table + SVG.
- `GET /projects/{project_id}/bom` — Bill of Materials JSON (`?format=csv` for CSV download).
- `GET /projects/{project_id}/firmware` — Generated `.ino` code, libraries, and latest compile report.
- `PUT /projects/{project_id}/firmware` — Save edited firmware source as a new version.
- `POST /projects/{project_id}/firmware/compile` — Compile firmware using `arduino-cli`.
- `POST /projects/{project_id}/simulation/run` — Execute `ngspice` simulation for supported subcircuits.
- `GET /projects/{project_id}/simulation` — List simulation runs.
- `GET /projects/{project_id}/simulation/{simulation_id}` — Get simulation run details and waveform data.
- `GET /projects/{project_id}/validation` — Latest electrical validation report.
- `POST /projects/{project_id}/validation/run` — Re-run deterministic ERC validation.
- `GET /projects/{project_id}/assembly` — Generated assembly guide markdown & structured steps.

## Contextual AI Assistant
- `POST /projects/{project_id}/assistant` — Ask questions or request HPS modifications.

## Versioning & Export
- `GET /projects/{project_id}/versions` — List project versions.
- `GET /projects/{project_id}/versions/{version_id}` — View snapshot.
- `POST /projects/{project_id}/versions/{version_id}/restore` — Restore previous version.
- `POST /projects/{project_id}/export` — Build complete downloadable ZIP.
- `GET /projects/{project_id}/exports` — List exports.
- `GET /projects/{project_id}/exports/{export_id}/download` — Download generated ZIP.

## Hardware Catalogue
- `GET /components` — List verified boards and components (`?category=...&q=...`).
- `GET /components/{component_id}` — Full component specs, pins, electrical limits, datasheet.
