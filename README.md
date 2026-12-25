# Prompt-to-Circuit AI

> Describe your hardware idea. Get a complete circuit, firmware, and engineering project.

---

## About

**Prompt-to-Circuit AI** is a full-stack AI-powered hardware engineering platform that transforms natural-language project descriptions into structured, validated, editable, and downloadable electronics projects.

Rather than relying on an LLM to hallucinate pin numbers or electrical specifications, the platform strictly separates **probabilistic AI reasoning** from **deterministic hardware engineering**:

- The **LLM layer** (Groq primary, NVIDIA secondary fallback) understands natural-language requirements, drafts specifications, and powers the contextual workspace assistant.
- The **deterministic engineering engine** handles verified component lookup, conflict-free pin allocation, electrical rule checks (ERC), KiCad schematic & SKiDL script generation, SVG/PNG rendering, interactive React Flow wiring topology, Arduino C++ firmware generation, real `arduino-cli` compilation, and real `ngspice` analog simulation where supported.

Every generated artifact derives from a single versioned **Hardware Project Specification (HPS v1.0)** so schematics, wiring diagrams, BOM tables, firmware pin constants, assembly guides, and ZIP exports never drift apart.

---

## Key Features

- **Canonical HPS v1.0** — Versioned single source of truth across every engineering artifact and revision snapshot.
- **Verified Hardware Catalogue** — 4 Arduino boards (Uno R3, Nano Classic, Mega 2560, Leonardo) and 26 verified components (sensors, actuators, displays, communication modules, passives, and discrete semiconductors).
- **Electrical Rule Checks (ERC)** — Deterministic checks for voltage compatibility, current budgets, pin conflicts, ground returns, LED current limiting, and inductive load isolation.
- **Schematic & Netlist Viewer** — Zoomable/pannable CAD SVG schematic with dedicated non-overlapping orthogonal routing lanes, KiCad (`.kicad_sch`, `.kicad_pro`), SKiDL Python script, netlist inspector, and crisp 2× PNG/SVG export.
- **Interactive Wiring Diagram** — React Flow topology with per-pin handles, click-to-isolate routing, searchable pin-to-pin connection table, and PNG/SVG/CSV export.
- **Firmware Workspace** — Monaco Editor with Arduino C++ syntax highlighting, library detection, real `arduino-cli` compilation, `90s` cold-compile timeout, and automatic missing-library installation & retry.
- **Simulation Workspace** — Real `ngspice` `.cir` netlist generation and transient simulation with Recharts waveforms and honest reporting of unsupported digital/MCU modules.
- **Contextual AI Engineering Assistant** — Markdown rendering (including GFM tables, code blocks, lists, and blockquotes), project-aware initial prompts, contextual follow-up chips, and versioned HPS edits.
- **Step-by-Step Assembly Guide** — Phased instructions with wire colors, polarity cautions, calibration guidance, troubleshooting table, clean Markdown rendering, and print/PDF export.
- **Complete ZIP Export & Version History** — Downloadable project archives containing only genuinely generated files, plus snapshot comparison and restore.
- **Profile & Theme Settings** — Account details, default target board, default simulation window, and persistent Dark Workbench / Light Paper themes.
- **8 Starter Templates** — Streetlight, Smart Irrigation, Climate Monitor, Parking Sensor, IR Obstacle Gate, Bluetooth Relay Controller, Dual-Motor Robot Driver, and Wi-Fi Greenhouse Sensor Node.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, React Flow, Monaco Editor, Recharts, TanStack Query, Zustand, Lucide Icons |
| **Backend** | Python, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, Celery/Redis (optional) |
| **Database & Auth** | Supabase REST, Auth & Storage (using only `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` — no `DATABASE_URL` required) + local SQLite cache |
| **AI Providers** | Groq API (primary) + NVIDIA API (secondary fallback) |
| **Hardware Tools** | KiCad-compatible schematics, SKiDL scripts, `arduino-cli`, `ngspice` |

---

## Quick Start

### 1. Configure Environment

```powershell
cp .env.example .env
```

Fill in:
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (never expose the service-role key to the frontend)
- `GROQ_API_KEY` and `NVIDIA_API_KEY`
- Optional explicit tool paths: `ARDUINO_CLI_PATH`, `NGSPICE_PATH`

### 2. Supabase Schema & Storage Buckets

Run [`supabase/migrations/20260101000000_initial_schema.sql`](supabase/migrations/20260101000000_initial_schema.sql) in the Supabase SQL Editor, then create the `project-artifacts` (private) and `hardware-assets` (public) storage buckets.

### 3. Start Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- API Health: `http://localhost:8000/api/v1/system/health`
- Swagger Docs: `http://localhost:8000/docs`

### 4. Start Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 5. Run Tests & Production Build

```powershell
# Backend tests
cd backend
.\.venv\Scripts\python -m pytest -v

# Frontend type-check & build
cd frontend
npm run build
```

---

## Repository Structure

```text
Circuit-AI/
├── backend/         # FastAPI API, HPS schema, AI providers, circuit/firmware/SPICE pipeline, tests
├── frontend/        # React + TypeScript + Vite engineering workspace
├── supabase/        # PostgreSQL migrations, RLS policies, seed SQL, config
├── docs/            # Architecture, database, API, and hardware support documentation
├── docker-compose.yml
└── .env.example
```

---

## Safety & Engineering Honesty

- Automated electrical rule checks (ERC) do **not** guarantee physical safety or functionality. Always verify component ratings, polarity, and power supplies before energizing hardware.
- `ngspice` simulates supported analog/discrete subcircuits only; unsupported digital-protocol ICs, RF modules, and microcontroller firmware execution are explicitly labeled rather than fabricated.
- `arduino-cli` compilation status always reflects real compiler output.

---

## Documentation

- [Architecture](docs/architecture.md)
- [Database Schema](docs/database.md)
- [API Reference](docs/api.md)
- [Hardware & Simulation Support](docs/hardware-support.md)
