# Lantern — Offline Emergency Assistant

**Lantern** is an offline-first mobile emergency assistant that maps panicked, free-form text from a user to structured **first-response emergency plan cards** with interactive **decision trees** — powered by an on-device fine-tuned small language model (`SmolLM2-135M-Instruct` + hot-swappable LoRA adapters).

When online, the phone downloads the quantized base model **once** (~95 MB) and periodically syncs only **updated emergency cards** and **tiny fine-tuned LoRA adapters** (~2–6 MB) from the backend. When offline (or in Airplane Mode), everything runs 100% locally on the phone.

> **Safety Disclaimer:** This is a hackathon prototype for first-response guidance and decision support. It is not a substitute for professional medical care or emergency services. Always call local emergency services (911 / 112 / 999) immediately in life-threatening situations.

---

## System Architecture

```mermaid
flowchart LR
    Tavily["Tavily Scanner\n(Authoritative Guidelines\n& Breaking Hazards)"] --> Server["FastAPI Server\n(server/)"]
    Server --> CH[("ClickHouse\nCards, Model Releases,\nTavily Logs, Telemetry")]
    CH -->|"Taxonomy +\nCard Catalog"| Distil["Distil Labs\nFine-tune SmolLM2-135M\n-> PEFT LoRA Adapter"]
    Distil -->|"convert_lora_to_gguf.py\n(~2–6 MB)"| Server
    Server -->|"Initial: Base GGUF (~95 MB)\nSync: Card Delta + LoRA GGUF"| Phone["Offline Phone App\n(Expo + llama.rn + SQLite)\nFree-text -> Card IDs -> Tree"]
    Aikido["Aikido Security\n(SAST, SCA, Secrets,\nDockerfile & Container CI)"] -.->|"Hardens & gates builds"| Server
    Aikido -.->|"Hardens & gates builds"| Phone
```

---

## Directory Setup & Architectural Decisions

This repository is structured as a **single contract-first monorepo** designed for **4 teammates working in parallel during a 48-hour hackathon** with minimal merge conflicts.

```text
lantern/
├── contracts/                  # Frozen shared schemas, canonical taxonomy & OpenAPI spec
│   ├── card.schema.json        # JSON Schema (Draft 2020-12) for cards & decision trees
│   ├── taxonomy.json           # Canonical list of 50 English first-response card_ids
│   ├── sync.openapi.yaml       # REST API contract for incremental sync & admin endpoints
│   └── examples/               # Sample sync, model-release, Tavily, telemetry & routing fixtures
├── data/                       # Curated English emergency cards & validator
│   ├── seed-cards/             # One JSON file per canonical card_id
│   └── scripts/validate_cards.py
├── ml/                         # Distil Labs training pipeline + LoRA-to-GGUF export
│   ├── distil/                 # config.yaml & job_description.json
│   └── scripts/export_lora_gguf.sh
├── server/                     # FastAPI backend, ClickHouse DDL & continuous update worker
│   ├── app/                    # main.py (API), auth.py (X-Admin-Key), store.py (ClickHouse + fallback)
│   ├── db/001_init.sql         # ClickHouse schema (cards, releases, ingest, telemetry, devices, runs)
│   ├── workers/                # 4-stage pipeline: tavily_scanner -> card_updater -> retrain_trigger -> notifier
│   └── Dockerfile              # Hardened non-root container (Aikido-friendly & Cloud Run ready)
├── AGENTS.md                   # Agent context: architecture, canonical router system prompt & UI guardrails
├── mobile/                     # React Native (Expo) OLED Dark/Light UI + offline engine + SQLite + llama.rn hook
│   ├── App.tsx                 # Root shell (Help & Profile tabs, hardware back, EmergencyCallModal)
│   ├── DESIGN_LANGUAGE.md      # Full design system tokens, typography, ergonomics & UI-agent prompt
│   ├── prototype/              # Interactive browser Android UI/UX prototype (lantern-ui.html)
│   └── src/                    # ui/ (theme, screens, components), engine/ (router, decisionTree, systemPrompt), storage/, types/
├── infra/                      # Local Docker Compose (ClickHouse + Server)
└── .github/workflows/ci.yml    # Automated contract/card validation + Aikido CI hook
```

### Why These Directory & Stack Decisions Were Made

1. **Single Monorepo with Strict Folder Ownership (not multi-repo)**
   - In a 2-day hackathon, multi-repo coordination wastes hours on version drift and broken API shapes.
   - Each teammate owns a separate top-level folder (`mobile/`, `ml/`, `server/`, `data/`+`contracts/`+`.github/`), so everyone can work on parallel branches without stepping on each other's files.

2. **Contract-First `contracts/` Folder Frozen in Hours 0–2**
   - `contracts/taxonomy.json` fixes the canonical kebab-case `card_id` slugs upfront (50 core English first-response situations across 9 categories). This lets **ML** start Distil Labs synthetic data generation immediately without waiting for all 50 decision trees to be authored.
   - `contracts/card.schema.json` enforces a strict decision-tree graph structure (`root_node_id`, typed `question`/`action`/`terminal` nodes, `warning`, `timer_seconds`, `call_emergency_prompt`) so **Mobile** can build the interactive stepper against real seed cards on Hour 1.
   - `contracts/sync.openapi.yaml` locks the incremental sync protocol (`GET /api/sync?cards_version=X&adapter_version=Y`) so **Backend** and **Mobile** integrate cleanly.

3. **Why `data/` Is Separated From `server/` and `mobile/`**
   - Emergency card content is shared by three consumers: the **validator in CI**, the **FastAPI server / ClickHouse loader** (including automatic local fallback when ClickHouse isn't running), and **Mobile** (as Day-1 mock fixtures). Keeping `data/seed-cards/` at the top level avoids duplicating JSON files across folders.

4. **Why Base-Once + LoRA Sync Fits Distil Labs & `ml/`**
   - Distil Labs natively supports `SmolLM2-135M-Instruct` and always outputs a **LoRA adapter** (`model-adapter/` inside `model.tar`), never duplicating the base model weights.
   - Setting `tuning.lora_r: 16` in `ml/distil/config.yaml` keeps the converted GGUF LoRA adapter (`ml/scripts/export_lora_gguf.sh` via `llama.cpp`'s `convert_lora_to_gguf.py`) down to **~2–6 MB**, enabling fast incremental over-the-air model updates while the ~95 MB `SmolLM2-135M-Instruct-Q4_K_M.gguf` base model stays cached on the phone.
   - Binary model weights (`*.gguf`, `*.tar`, `*.safetensors`) are excluded via `.gitignore` so the git repo stays lightweight.
   - *Built-in fallback plan:* If 135M plateaus on 50 classes, Distil Labs supports drop-in small upgrades (`gemma-3-270m-it`, `LFM2.5-350M`, `Qwen3-0.6B`) with zero architectural change.

5. **Why Python + FastAPI for `server/`**
   - Matches `ml/` and `data/scripts/` in one language (Python 3.12), with first-party SDKs for ClickHouse (`clickhouse-connect`), Tavily (`tavily-python`), and JSON Schema validation (`jsonschema`).
   - Includes a seed-file fallback mode so Mobile can run `uvicorn app.main:app` locally even before ClickHouse is provisioned.

6. **Why ClickHouse for `server/db/`**
   - `ReplacingMergeTree(version)` on `cards` makes incremental mobile sync trivial (`WHERE version > client_version`).
   - `model_releases` tracks every Distil Labs LoRA release, its evaluation score, compatible card version, system prompt, and SHA-256 checksum.
   - `knowledge_ingest` stores Tavily scan discoveries and review status, while `triage_telemetry` captures anonymized offline triage logs synced back when online to close the Distil Labs retraining loop.

7. **Why React Native (Expo Dev Build) + `llama.rn` for `mobile/`**
   - `llama.rn` wraps `llama.cpp` natively on iOS and Android and supports loading a base `.gguf` model together with a dynamically hot-swapped LoRA `.gguf` adapter completely offline.
   - `expo-sqlite` caches synced cards locally and provides an **FTS5 keyword fallback** alongside the LLM so responders never hit a dead end if the model outputs an unknown ID.

8. **Why Hardened Docker + `.github/workflows/ci.yml` for Aikido Security**
   - Emergency guidance must be tamper-resistant: `server/Dockerfile` runs as a dedicated non-root user on a minimal `python:3.12-slim` image, SHA-256 checksums verify synced adapters, and `.github/workflows/ci.yml` validates schemas/trees on every PR alongside **Aikido Security** (SAST, SCA dependency scanning, secret scanning, and Dockerfile/container checks).

---

## 4-Person Hackathon Ownership

| Teammate | Role | Primary Folders | Day-1 Unblocked Start |
|---|---|---|---|
| **Person 1** | Mobile & On-Device Inference | `mobile/` | Load stock `SmolLM2-135M-Instruct-Q4_K_M.gguf` + `data/seed-cards/` |
| **Person 2** | ML & Distil Labs Pipeline | `ml/` | Start Distil Labs synthgen & training from `contracts/taxonomy.json` |
| **Person 3** | Backend, ClickHouse & Tavily | `server/`, `infra/` | Build ClickHouse queries + Tavily scanner against `contracts/sync.openapi.yaml` |
| **Person 4** | Emergency Cards, Aikido & Demo | `data/`, `contracts/`, `.github/` | Author remaining 45 cards, connect Aikido Security, build demo flow |

---

## Quickstart

### 1. Environment Setup
```bash
cp .env.example .env
# Fill in CLICKHOUSE_*, TAVILY_API_KEY, and DISTIL_API_KEY
```

### 2. Validate Contracts & Emergency Cards
```bash
python3 data/scripts/validate_cards.py
```

### 3. Run Backend + ClickHouse Locally
```bash
# Option A: Full stack with local ClickHouse
docker compose -f infra/docker-compose.yml up --build

# Option B: FastAPI standalone (auto-falls back to data/seed-cards/*.json)
cd server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Verify:
- Health: `curl http://localhost:8000/health`
- Delta sync: `curl "http://localhost:8000/api/sync?cards_version=0&adapter_version=0"`
- Trigger Tavily scan: `curl -X POST http://localhost:8000/api/tavily/scan -H "Content-Type: application/json" -d '{"topic":"updated CPR guidelines"}'`

### 4. Bootstrap Mobile App (Person 1)
See [`mobile/README.md`](mobile/README.md) for Expo Dev Build + `llama.rn` setup.

### 5. Train & Export LoRA Adapter (Person 2)
See [`ml/README.md`](ml/README.md) for Distil Labs workflow and `ml/scripts/export_lora_gguf.sh`.

### 6. Connect Aikido Security (Person 4)
1. Link this GitHub repo in the Aikido Security dashboard (enables SAST, SCA, secrets, IaC, and Dockerfile scanning on every PR).
2. Enable PR gating on `master` and resolve all findings before demo freeze.

---

## 48-Hour Hackathon Milestones

- **Hours 0–2:** Freeze `contracts/`, provision ClickHouse Cloud (or Docker), connect repo to Aikido.
- **Hours 2–8:** Parallel build across all 4 tracks (offline base model on phone, Distil Labs v1 run, ClickHouse + Tavily API live, 48 validated cards).
- **Hours 8–12 (Checkpoint #1):** Convert Distil Labs `model.tar` -> `adapter-v1.gguf`, sync to phone, turn on **Airplane Mode**, verify end-to-end routing -> decision tree.
- **Hours 12–20:** Distil Labs v2 iteration (`adapter-v2.gguf` hot-swap demo), live Tavily discovery -> new card v2 -> phone delta sync, green Aikido dashboard.
- **Hours 20–24:** Code freeze, pre-cache demo devices, rehearse Airplane Mode stage demo.
