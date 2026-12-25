# Prompt-to-Circuit AI

> Describe your hardware idea. Get a complete circuit, firmware, simulation, and downloadable engineering project.

[![Backend](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square)](backend/)
[![Frontend](https://img.shields.io/badge/Frontend-React%20%2B%20TypeScript-3867F5?style=flat-square)](frontend/)
[![Database](https://img.shields.io/badge/Database-Supabase-169B70?style=flat-square)](supabase/)

---

## About

**Prompt-to-Circuit AI** is a full-stack AI-powered hardware engineering platform that transforms natural-language project descriptions into structured, validated, editable, and downloadable electronics projects.

The platform separates **probabilistic AI reasoning** from **deterministic hardware engineering**:

- **AI Layer** (Groq primary, NVIDIA secondary fallback — supports **Bring Your Own API Key** per user in Settings while keeping models managed by the system) extracts project requirements, generates tailored Arduino C++ firmware strictly bound to allocated pins, and powers the contextual workspace assistant.
- **Deterministic Engineering Layer** handles verified component lookup, conflict-free pin allocation, electrical rule checks (ERC), KiCad schematic & SKiDL script generation, CAD SVG/PNG rendering, interactive per-pin React Flow wiring topology, real `arduino-cli` compilation, and real `ngspice` analog simulation.

Every artifact derives from a single versioned **Hardware Project Specification (HPS v1.0)** so schematics, wiring diagrams, BOMs, firmware pin constants, assembly guides, and ZIP exports never drift apart.

---

## Release Highlights (`v1.1` — Arctic White Redesign & Cloud Ready)

- **Arctic White Default Theme + Dark Mode** matching the unified 18-screen Stitch design system (`Inter` + `JetBrains Mono`).
- **Dual Navigation Shells:** Persistent global sidebar (`Dashboard`, `My Projects`, `Hardware Catalogue`, `Templates`, `Settings`) and grouped workspace sidebar (`Project`, `Design`, `Engineering`, `Documentation`) with **13 nested workspace routes** and mobile/tablet slide-over drawers.
- **BYO API Keys in Settings:** Each user can save their own **Groq** & **NVIDIA** API keys securely server-side (masked previews only; system models locked).
- **LLM-Only Firmware Generation:** No silent fallback to static template code — Groq/NVIDIA write custom sketches strictly matched to the canonical HPS pins & connections, compiled with `arduino-cli` (`--jobs 1` + thread lock to stay within 512 MB RAM).
- **36 Verified Components & 4 Arduino Boards:** Added PIR (`HC-SR501`), MQ-2 gas, BMP280, MPU-6050, DS18B20, 10kΩ potentiometer, RGB LED, rain sensor, sound sensor, and flame sensor.
- **16 Verified Starter Templates** across IoT, Robotics, Home Automation, Sensor Systems, and Industrial Automation.
- **Zero-Overlap Wiring Diagram & CAD Schematic:** Dedicated per-pin React Flow handles, click-to-isolate routing, crisp 2× PNG/SVG/CSV exports.
- **Markdown AI Assistant:** Full GFM table rendering, code blocks, dynamic initial suggestions, and contextual follow-up chips.
- **In-App Notifications:** Replaced all browser `confirm()` popups with accessible in-app `<ConfirmDialog />` and toast notifications.
- **Supabase REST & Storage Persistence:** Syncs all tables and mirrors exported ZIPs to `project-artifacts` using only `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` (no `DATABASE_URL` required).
- **Lightweight Health Endpoint:** `GET /health` returns instant `200 {"status": "ok"}` for Render health checks and keep-alive pings.

---

## Quick Start (Local)

```powershell
# 1. Configure environment
cp .env.example .env

# 2. Backend
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 3. Frontend (new terminal)
cd frontend
npm install
npm run dev
```

- **App:** `http://localhost:5173`
- **API Docs:** `http://localhost:8000/docs`
- **Health Ping:** `http://localhost:8000/health`
- **Detailed System Health:** `http://localhost:8000/api/v1/system/health`

---

## Hosting Guide (Render + Supabase)

### 1. Supabase Setup
1. Create a Supabase project.
2. Run [`supabase/migrations/20260101000000_initial_schema.sql`](supabase/migrations/20260101000000_initial_schema.sql) in the SQL Editor.
3. Create Storage buckets: `project-artifacts` (private) and `hardware-assets` (public).
4. Copy `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY`.

### 2. Backend on Render (Docker Web Service)
- **Root Directory:** `backend`
- **Runtime:** Docker (`backend/Dockerfile` pre-installs `ngspice`, `arduino-cli`, `arduino:avr`, and 5 common libraries)
- **Health Check Path:** `/health`
- **Environment Variables:**
  ```env
  APP_ENV=production
  DEBUG=false
  SECRET_KEY=<long-random-secret>
  AUTH_MODE=supabase
  SUPABASE_URL=https://<project>.supabase.co
  SUPABASE_ANON_KEY=<anon-key>
  SUPABASE_SERVICE_ROLE_KEY=<secret-key>
  SUPABASE_STORAGE_BUCKET_PRIVATE=project-artifacts
  SUPABASE_STORAGE_BUCKET_PUBLIC=hardware-assets
  LLM_PROVIDER=groq
  LLM_FALLBACK_PROVIDER=nvidia
  GROQ_MODEL=openai/gpt-oss-120b
  NVIDIA_MODEL=nvidia/nemotron-3.5-super-vl-120b-a12b
  GROQ_API_KEY=<optional-system-fallback>
  NVIDIA_API_KEY=<optional-system-fallback>
  CORS_ORIGINS=https://<your-frontend-domain>
  ARDUINO_CLI_PATH=arduino-cli
  NGSPICE_PATH=ngspice
  ```
- **Memory note:** `arduino-cli` compiles are serialized with `--jobs 1` + a process lock so **512 MB Free** works for single-user / demo traffic. Use **1–2 GB RAM** for multi-user production.

### 3. Frontend (Render Static Site / Vercel / Cloudflare Pages)
- **Root Directory:** `frontend`
- **Build Command:** `npm install && npm run build`
- **Publish Directory:** `dist`
- **Environment Variables:**
  ```env
  VITE_API_BASE_URL=https://<your-backend>.onrender.com/api/v1
  VITE_SUPABASE_URL=https://<project>.supabase.co
  VITE_SUPABASE_ANON_KEY=<anon-key>
  ```

### 4. Keep-Alive Ping (Prevent Free-Tier Sleep)
Point UptimeRobot / cron-job.org / Better Stack at:
```text
GET https://<your-backend>.onrender.com/health
Interval: every 10–14 minutes
```

---

## Verification

```powershell
# Backend tests
cd backend
.\.venv\Scripts\python -m pytest -v

# Frontend type-check & production build
cd frontend
npm run build
```

## Documentation
- [Design Spec (Arctic White)](docs/design-spec.md)
- [Architecture](docs/architecture.md)
- [Database Schema](docs/database.md)
- [API Reference](docs/api.md)
- [Hardware & Simulation Support](docs/hardware-support.md)
