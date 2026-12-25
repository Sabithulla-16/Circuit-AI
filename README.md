<div align="center">

<img src="frontend/public/logo.svg" alt="Prompt-to-Circuit AI Logo" width="84" height="84" />

# Prompt-to-Circuit AI

**Turn natural-language hardware ideas into validated circuits, schematics, wiring diagrams, compiled Arduino firmware, ngspice simulations, and downloadable engineering projects.**

<p>
  <img src="https://img.shields.io/badge/Release-v1.1.0-3867F5?style=flat-square" alt="Release v1.1.0" />
  <img src="https://img.shields.io/badge/Frontend-React%2018%20%7C%20TypeScript%20%7C%20Vite-13B8CE?style=flat-square" alt="Frontend" />
  <img src="https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.11-009688?style=flat-square" alt="Backend" />
  <img src="https://img.shields.io/badge/Database-Supabase%20REST%20%2B%20Storage-169B70?style=flat-square" alt="Supabase" />
  <img src="https://img.shields.io/badge/AI-Groq%20%7C%20NVIDIA-D99224?style=flat-square" alt="AI Providers" />
  <img src="https://img.shields.io/badge/EDA-KiCad%20%7C%20SKiDL%20%7C%20ngspice%20%7C%20Arduino%20CLI-182235?style=flat-square" alt="EDA Tools" />
</p>

</div>

---

## About

**Prompt-to-Circuit AI** is an end-to-end AI-powered electronics engineering workspace. Instead of letting an LLM guess pin numbers or invent electrical specs, the platform enforces a strict boundary between **probabilistic AI reasoning** and **deterministic hardware engineering**:

- The **LLM layer** (Groq primary, NVIDIA fallback — with **Bring Your Own API Key** per user in Settings) interprets natural-language prompts, writes custom Arduino C++ firmware strictly bound to the allocated pins, and powers the contextual Markdown assistant.
- The **deterministic engineering engine** handles verified component lookup, conflict-free pin allocation, electrical rule checks (ERC), KiCad `.kicad_sch` / SKiDL script generation, CAD SVG/PNG rendering, interactive per-pin wiring topology, real `arduino-cli` compilation, and real `ngspice` analog simulation.

Every generated artifact derives from one canonical, versioned **Hardware Project Specification (HPS v1.0)** so schematics, wiring diagrams, BOM tables, firmware constants, assembly guides, and ZIP archives stay 100% in sync.

---

## System Architecture

```text
+-------------------------------------------------------------------------+
|                     FRONTEND  (React + TypeScript + Vite)               |
|  Arctic White Default Theme + Dark Mode  |  Global & Workspace Shells   |
|  React Flow Wiring  |  Monaco C++ IDE  |  Recharts Waveforms  |  AI     |
+------------------------------------+------------------------------------+
                                     |  HTTPS / REST + Bearer Auth
                                     v
+-------------------------------------------------------------------------+
|                       BACKEND  (FastAPI + Pydantic v2)                  |
|                                                                         |
|  [ AI Orchestration ]             [ Deterministic Engineering Engine ]  |
|   - ModelRouter (Groq -> NVIDIA)   - Verified Catalogue (36 parts)      |
|   - Per-user BYO API Keys          - Conflict-free Pin Allocator        |
|   - Requirement Analyzer           - Circuit Planner & Netlist Gen      |
|   - LLM-Only Firmware Writer       - Electrical Validator (ERC)         |
|   - Contextual Assistant           - KiCad / SKiDL / SVG Schematic Gen  |
|                                    - Assembly Guide & ZIP Exporter      |
|                                                                         |
|  [ External Hardware Binaries ]                                         |
|   - arduino-cli (avr-gcc, --jobs 1 + lock)  -> real .hex & build log    |
|   - ngspice                                 -> real .cir & waveforms    |
|   - kicad-cli (local EDA)                   -> native KiCad 10 support  |
+-------------------+-----------------------------------+-----------------+
                    |                                   |
                    v                                   v
+----------------------------------+  +-----------------------------------+
|   SUPABASE (REST + Auth + RLS)   |  |    SUPABASE PRIVATE STORAGE       |
|  - Supabase Auth (users & JWT)   |  |  - Fast runtime relational state  |
|  - REST tables (RLS isolated)    |  |  - Mirrors 1:1 with Supabase      |
|  - Storage: project-artifacts    |  +-----------------------------------+
|  (URL + Anon + Secret key only)  |
+----------------------------------+
```

### Canonical Generation Pipeline

```text
User Prompt
    |
    v
[ 01. Requirement Analysis ]  ->  Structured intent & components (LLM)
    |
    v
[ 02. Component Selection  ]  ->  Verified ratings & footprints (Catalogue)
    |
    v
[ 03. Pin Allocation & Plan ] ->  Conflict-free MCU pins & nets (HPS v1.0)
    |
    v
[ 04. Electrical Validation ] ->  Voltage, current, ground & load ERC
    |
    v
[ 05. Schematic & Wiring   ]  ->  KiCad, SKiDL, CAD SVG/PNG & React Flow
    |
    v
[ 06. LLM Firmware Write   ]  ->  Tailored Arduino C++ (strict HPS pins)
    |
    v
[ 07. arduino-cli Compile  ]  ->  Real avr-gcc compile + auto-lib retry
    |
    v
[ 08. ngspice Simulation   ]  ->  Real analog transient (.cir + waveforms)
    |
    v
[ 09. Assembly & Export    ]  ->  Markdown guide, version history & ZIP
```

---

## Key Features

- **Unified Arctic White Workspace** — Clean light-first design system with full Dark Mode parity, persistent global sidebar, grouped workspace sidebar (`Project`, `Design`, `Engineering`, `Documentation`), 13 nested routes, and tablet/mobile slide-over drawers.
- **36 Verified Components & 4 Arduino Boards** — Uno R3, Nano Classic, Mega 2560, Leonardo, plus sensors (`LDR`, `Soil Moisture`, `HC-SR04`, `IR`, `DHT11`, `DHT22`, `PIR HC-SR501`, `MQ-2`, `BMP280`, `MPU-6050`, `DS18B20`, `Rain`, `Sound`, `Flame`), actuators, displays (`LCD 16x2`, `I2C LCD`, `OLED SSD1306`), comms (`HC-05`, `ESP8266`), controls, and passives.
- **16 Verified Starter Templates** — Streetlight, Smart Irrigation, Climate Monitor, Parking Sensor, IR Obstacle Gate, Bluetooth Relay, Dual-Motor Robot Driver, Wi-Fi Greenhouse Node, Temp-Controlled Fan, Soil Dryness Alarm, Doorway Alarm, Smart Dustbin, Garden Controller, Bluetooth Rover, Lab Environment Monitor, and Light-Tracking Servo.
- **Bring Your Own API Keys (Settings)** — Per-user **Groq** and **NVIDIA** keys stored server-side with masked previews only; system models stay centrally managed.
- **Zero-Overlap Wiring & CAD Schematic** — Dedicated per-pin React Flow handles, click-to-isolate wire tracing, numbered routing lanes, and high-res 2× PNG / SVG / CSV exports.
- **Monaco Firmware IDE + Real Compilation** — Full C++ syntax highlighting, LLM-only code generation strictly matching HPS pins (no silent static fallback), serialized `arduino-cli` compilation (`--jobs 1`), and automatic allowlisted library installation.
- **Honest ngspice Simulation** — Real `.cir` netlist generation and transient waveforms for supported analog subcircuits, explicitly labeling unsupported digital/RF/MCU modules instead of fabricating graphs.
- **Markdown AI Assistant** — GFM table rendering, fenced code blocks, project-aware starter prompts, contextual follow-up chips, and versioned HPS edits.
- **In-App Notifications** — Accessible toast notifications and confirmation dialogs replacing native browser popups.
- **Complete ZIP Export & Version History** — Downloads only genuinely generated files with immutable HPS version snapshots and restore support.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, React Flow, Monaco Editor, Recharts, TanStack Query, Zustand, Lucide Icons |
| **Backend** | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, httpx |
| **Database, Auth & Storage** | Supabase Auth, REST API, Storage (`project-artifacts` / `hardware-assets`) using URL + Anon + Secret Key only |
| **AI Providers** | Groq API (primary) + NVIDIA API (secondary fallback) |
| **EDA & Tooling** | KiCad 10 (`kicad-cli`), SKiDL scripts, `arduino-cli` (`avr-gcc`), `ngspice` |

---

## Quick Start (Local Development)

### 1. Environment Configuration
```powershell
cp .env.example .env
```
Set your `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY`. Optionally set system `GROQ_API_KEY` / `NVIDIA_API_KEY` (or let each user add their own in **Settings**).

### 2. Supabase Schema & Storage
1. Run [`supabase/migrations/20260101000000_initial_schema.sql`](supabase/migrations/20260101000000_initial_schema.sql) in the Supabase SQL Editor.
2. Create Storage buckets: `project-artifacts` (private) and `hardware-assets` (public).

### 3. Run Backend & Frontend
```powershell
# Terminal 1 — Backend
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

- **Web App:** `http://localhost:5173`
- **Swagger API Docs:** `http://localhost:8000/docs`
- **Health Ping:** `http://localhost:8000/health`
- **System Capabilities:** `http://localhost:8000/api/v1/system/health`

---

## Installing Hardware Engineering Tools (Local)

These tools are optional for browsing projects, schematics, and BOMs, and **required** for real firmware compilation and circuit simulation. (They are pre-installed automatically in `backend/Dockerfile` for Docker/Render deployments.)

### 1. Arduino CLI + AVR Core + Libraries

**Windows (PowerShell):**
```powershell
winget install --id ArduinoSA.CLI --exact
# Restart terminal, then install the AVR board core & standard libraries:
arduino-cli core update-index
arduino-cli core install arduino:avr
arduino-cli lib install "LiquidCrystal I2C" "DHT sensor library" "Adafruit SSD1306" "Adafruit GFX Library" "Servo"
```

**macOS (Homebrew):**
```bash
brew install arduino-cli
arduino-cli core update-index
arduino-cli core install arduino:avr
arduino-cli lib install "LiquidCrystal I2C" "DHT sensor library" "Adafruit SSD1306" "Adafruit GFX Library" "Servo"
```

**Linux (Ubuntu / Debian):**
```bash
curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | sh -s -- -b /usr/local/bin
arduino-cli core update-index
arduino-cli core install arduino:avr
arduino-cli lib install "LiquidCrystal I2C" "DHT sensor library" "Adafruit SSD1306" "Adafruit GFX Library" "Servo"
```

### 2. ngspice (Analog Circuit Simulation)

**Windows (PowerShell):**
```powershell
# Download the official 64-bit Windows archive (ngspice-47_64.7z) from SourceForge:
# https://sourceforge.net/projects/ngspice/files/ng-spice-rework/47/
# Install 7-Zip if needed:
winget install --id 7zip.7zip --exact
# Extract to C:\Tools\ngspice and set NGSPICE_PATH in .env:
# NGSPICE_PATH=C:\Tools\ngspice\Spice64\bin\ngspice_con.exe
```

**macOS (Homebrew):**
```bash
brew install ngspice
```

**Linux (Ubuntu / Debian):**
```bash
sudo apt-get update && sudo apt-get install -y ngspice
```

### 3. KiCad 10 (`kicad-cli`, Optional for Local EDA Editing)

**Windows (PowerShell):**
```powershell
winget install --id KiCad.KiCad --exact
```

**macOS (Homebrew):**
```bash
brew install --cask kicad
```

**Linux (Ubuntu / Debian):**
```bash
sudo apt-get update && sudo apt-get install -y kicad
```

### Verify Installed Tools
```powershell
arduino-cli version
ngspice --version          # Windows: C:\Tools\ngspice\Spice64\bin\ngspice_con.exe --version
kicad-cli version
```

Or visit **`http://localhost:8000/api/v1/system/health`** (or **Settings → AI Providers & Engineering Tools** in the web app).

---

## Environment Variables Reference

| Variable | Required | Description |
| :--- | :---: | :--- |
| `SECRET_KEY` | Yes | Random secret string (≥24 chars; required in production, never default) |
| `API_KEY_ENCRYPTION_KEY` | Yes (prod) | Fernet key for encrypting user LLM API keys (`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`) |
| `AUTH_MODE` | Yes | `supabase` (recommended) or `local` |
| `SUPABASE_URL` | Yes | Your Supabase project URL |
| `SUPABASE_ANON_KEY` | Yes | Supabase anon / publishable key |
| `SUPABASE_SERVICE_ROLE_KEY` | Yes | Supabase service / secret key (backend only — **never** expose to frontend) |
| `SUPABASE_STORAGE_BUCKET_PRIVATE` | Yes | Private bucket for artifacts/ZIPs (`project-artifacts`) |
| `SUPABASE_STORAGE_BUCKET_PUBLIC` | Yes | Public bucket for assets (`hardware-assets`) |
| `LLM_PROVIDER` | Yes | Primary LLM provider (`groq`) |
| `LLM_FALLBACK_PROVIDER` | Yes | Secondary fallback provider (`nvidia`) |
| `GROQ_MODEL` | Yes | System-managed Groq model (e.g., `openai/gpt-oss-120b`) |
| `NVIDIA_MODEL` | Yes | System-managed NVIDIA model (e.g., `nvidia/nemotron-3.5-super-vl-120b-a12b`) |
| `GROQ_API_KEY` | Optional | System fallback key (users can supply their own in **Settings**) |
| `NVIDIA_API_KEY` | Optional | System fallback key (users can supply their own in **Settings**) |
| `ARDUINO_CLI_PATH` | Optional | Path to `arduino-cli` binary (defaults to `arduino-cli` on `PATH`) |
| `NGSPICE_PATH` | Optional | Path to `ngspice` / `ngspice_con.exe` binary |
| `KICAD_CLI_PATH` | Optional | Path to `kicad-cli` binary |
| `CORS_ORIGINS` | Yes | Comma-separated allowed frontend URLs |
| `VITE_API_BASE_URL` | Frontend | Backend API base URL ending in `/api/v1` |
| `VITE_SUPABASE_URL` | Frontend | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Frontend | Supabase anon / publishable key |

---

## Exported Project ZIP Structure

```text
<project-name>-v<rev>/
├── README.md
├── hps.json                         # Canonical Hardware Project Specification (v1.0)
├── project.json                     # Project metadata & board target
├── schematic/
│   ├── project.kicad_pro            # KiCad 10 project file
│   ├── project.kicad_sch            # Editable KiCad schematic
│   ├── circuit_skidl.py             # Reproducible SKiDL Python script
│   ├── netlist.net                  # KiCad S-expression netlist
│   └── preview.svg                  # Rendered CAD schematic SVG
├── wiring/
│   ├── wiring.json                  # React Flow nodes & edges
│   └── connections.csv              # Exact pin-to-pin table
├── firmware/
│   ├── src/main.ino                 # LLM-generated Arduino C++ firmware
│   ├── libraries.txt                # Required Arduino libraries
│   └── compilation-report.json      # Real arduino-cli compile status & output
├── components/
│   └── bom.csv                      # Verified Bill of Materials
├── simulation/
│   ├── simulation.cir               # ngspice netlist
│   └── simulation-report.json       # Real measurements & limitations
└── documentation/
    ├── assembly-guide.md            # Phased step-by-step wiring & calibration guide
    └── validation-report.json       # Deterministic ERC check report
```

---

## Troubleshooting

- **`arduino-cli` not found after install:** Open a **new** terminal so Windows reloads your updated `PATH`, or set the full path in `ARDUINO_CLI_PATH`.
- **Firmware generation reports *"No LLM API key configured"*:** Add your own **Groq** or **NVIDIA** API key under **Settings → Personal AI Provider Keys**.
- **First-run compilation takes longer:** The backend serializes compiles (`--jobs 1`) with a `90s` timeout and auto-installs allowlisted missing libraries (`LiquidCrystal I2C`, `DHT`, `SSD1306`, `GFX`, `Servo`).
- **Simulation shows `unsupported`:** `ngspice` simulates analog/discrete subcircuits only; digital protocol sensors (`DHT11/22`, `HC-SR04`, `I2C` displays, RF modules) and ATmega firmware execution are intentionally marked `unsupported` rather than fabricated.
- **CORS error after deploying:** Add your exact deployed frontend HTTPS URL (without trailing slash) to `CORS_ORIGINS` on Render and restart the service.

---

## Deployment Guide (Render + Supabase)

### Backend — Render Docker Web Service
- **Root Directory:** `backend`
- **Runtime:** Docker (`backend/Dockerfile` pre-installs `ngspice`, `arduino-cli`, `arduino:avr`, and 5 common libraries)
- **Health Check Path:** `/health`
- **Environment Variables:** `APP_ENV=production`, `DEBUG=false`, `SECRET_KEY`, `API_KEY_ENCRYPTION_KEY`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET_PRIVATE=project-artifacts`, `SUPABASE_STORAGE_BUCKET_PUBLIC=hardware-assets`, `LLM_PROVIDER=groq`, `LLM_FALLBACK_PROVIDER=nvidia`, `GROQ_MODEL`, `NVIDIA_MODEL`, `CORS_ORIGINS=https://<your-frontend-url>`, `ARDUINO_CLI_PATH=arduino-cli`, `NGSPICE_PATH=ngspice`.
- **Keep-alive ping:** Monitor `GET https://<your-backend>.onrender.com/health` every 10–14 minutes via UptimeRobot or cron-job.org.

### Frontend — Static Site (Render / Vercel / Cloudflare Pages)
- **Root Directory:** `frontend`
- **Build Command:** `npm install && npm run build`
- **Publish Directory:** `dist`
- **Environment Variables:** `VITE_API_BASE_URL=https://<your-backend>.onrender.com/api/v1`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`.

---

## API Overview

| Group | Key Endpoints |
| :--- | :--- |
| **Health** | `GET /health`, `GET /api/v1/system/health` |
| **Auth & Profile** | `POST /auth/register`, `POST /auth/login`, `GET/PATCH /profile`, `GET/PUT /profile/api-keys` |
| **Projects** | `POST/GET /projects`, `GET/PATCH/DELETE /projects/{id}`, `POST /projects/{id}/generate`, `GET /projects/{id}/status` |
| **Artifacts** | `GET /circuit`, `/netlist`, `/wiring`, `/bom`, `/validation`, `/assembly`, `/versions`, `/exports` |
| **Firmware & Sim** | `GET/PUT /firmware`, `POST /firmware/compile`, `GET /simulation`, `POST /simulation/run` |
| **Assistant** | `GET/POST /projects/{id}/assistant` |
| **Catalogue** | `GET /boards`, `GET /components`, `GET /components/{id}` |

---

## Engineering Safety & Honesty

- Automated **ERC checks** do not guarantee physical safety or functionality—always verify component ratings, polarity, and external power supplies before energizing hardware.
- **`ngspice`** simulates supported analog/discrete subcircuits only; unsupported digital-protocol ICs, RF modules, and microcontroller firmware execution are explicitly labeled rather than fabricated.
- **`arduino-cli`** compilation status always reflects real `avr-gcc` compiler output.

---

## Repository Structure

```text
Circuit-AI/
├── backend/              # FastAPI API, HPS schema, LLM providers, circuit/firmware/SPICE pipeline
├── frontend/             # React + TypeScript + Vite Arctic White workspace, public/logo.svg & favicon.svg
├── supabase/             # PostgreSQL migrations, RLS policies, seed SQL, config
├── docs/                 # Design spec, architecture, database, API, and hardware support docs
├── docker-compose.yml
└── .env.example
```

## Documentation
- [Design Spec (Arctic White)](docs/design-spec.md)
- [Architecture](docs/architecture.md)
- [Database Schema](docs/database.md)
- [API Reference](docs/api.md)
- [Hardware & Simulation Support](docs/hardware-support.md)
