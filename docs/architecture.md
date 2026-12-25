# Prompt-to-Circuit AI — Architecture

## Core Separation of Concerns

Prompt-to-Circuit AI strictly separates probabilistic LLM reasoning from deterministic hardware engineering:

- **LLM Layer** (`backend/app/services/llm/`):
  - Parses natural-language prompts into structured requirement drafts.
  - Suggests project clarification questions when key electrical constraints are missing.
  - Provides contextual explanations and revision intents via the workspace assistant.
  - Optionally reviews generated Arduino firmware drafts.
  - **Never** invents component ratings, pin mappings, datasheets, or SPICE models.

- **Deterministic Engineering Layer** (`backend/app/services/`):
  - Verified component and board database lookup (`hardware/catalogue.py`).
  - Conflict-free pin allocation (`pin_allocator.py`).
  - Connection planning and netlist generation (`circuit_planner.py`, `netlist_generator.py`).
  - Rule-based electrical validation (`electrical_validator.py`).
  - KiCad schematic (`.kicad_sch`, `.kicad_pro`), SKiDL script, and SVG rendering (`schematic_generator.py`).
  - Interactive React Flow wiring graph and exact connection table (`wiring_generator.py`).
  - HPS-driven Arduino C++ firmware generation (`firmware_generator.py`).
  - Real `arduino-cli` compilation (`firmware_compiler.py`).
  - Real `ngspice` `.cir` generation and execution (`simulator.py`).
  - Step-by-step assembly guide (`assembly_guide.py`).
  - Complete ZIP packaging with real artifacts only (`project_exporter.py`).

## Canonical Source of Truth: HPS v1.0

Every generated artifact derives from the same versioned **Hardware Project Specification (HPS)** JSON document (`backend/app/schemas/hps.py`). Schematics, wiring diagrams, BOMs, firmware pin constants, netlists, and assembly instructions are never generated from separate conflicting lists.

## Generation Pipeline

```
USER PROMPT
  -> REQUIREMENT ANALYZER (LLM or deterministic keyword fallback)
  -> STRUCTURED HPS (v1.0)
  -> COMPONENT SELECTOR (Verified DB lookup)
  -> CIRCUIT PLANNER
  -> PIN ALLOCATOR
  -> NETLIST GENERATOR
  -> ELECTRICAL VALIDATOR
  -> SCHEMATIC GENERATOR (KiCad + SKiDL + SVG preview)
  -> WIRING GENERATOR (React Flow JSON + CSV + SVG)
  -> FIRMWARE GENERATOR (Arduino C++ from HPS)
  -> FIRMWARE COMPILER (arduino-cli, honest availability check)
  -> SIMULATION ENGINE (ngspice, honest availability & model check)
  -> ASSEMBLY GUIDE
  -> PROJECT EXPORTER (ZIP)
```

## Real-Time Updates

Pipeline progress is persisted to `project_jobs` and `project_events` so refreshing the browser never loses state. The frontend subscribes via Server-Sent Events (`/api/v1/projects/{project_id}/events`) and polls status cleanly as fallback.
