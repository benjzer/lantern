# Offline Mobile App (`mobile/`) — Person 1

Offline-first emergency assistant built with **React Native (Expo) + TypeScript**, **`expo-sqlite`** persistence, a deterministic offline router + decision-tree engine, and a pluggable `ModelAdapter` ready for **`llama.rn`** (`SmolLM2-135M-Instruct` base GGUF + hot-swappable Distil Labs LoRA `.gguf` adapters).

> **For AI Agents & Contributors:** Read [`DESIGN_LANGUAGE.md`](DESIGN_LANGUAGE.md) and the root [`AGENTS.md`](../AGENTS.md) before modifying screens, tokens, or routing prompts.

---

## Architecture & Module Layout

```text
mobile/
├── App.tsx                                # Root shell: SQLite boot, 2-tab nav (Help | Profile), hardware back, SOS modal
├── DESIGN_LANGUAGE.md                     # Full Apple-clean OLED Dark/Light tokens, typography, ergonomics & agent prompts
├── prototype/lantern-ui.html              # Standalone interactive Android UI/UX browser prototype
├── scripts/
│   ├── bundle-cards.mjs                   # Bundles ../data/seed-cards/*.json -> src/data/seedCards.json
│   └── verify-offline-backend.ts          # End-to-end offline engine verification (50 cards, 20 benchmarks, JSON guard, trees)
└── src/
    ├── index.ts                           # LanternOfflineBackend facade (cards, profile, model adapter, routing)
    ├── data/seedCards.json                # 50 bundled validated emergency cards for zero-network startup
    ├── types/contracts.ts                 # Shared TS types mirroring contracts/card.schema.json & sync.openapi.yaml
    ├── storage/
    │   ├── cardStore.ts                   # OfflineCardStore + synonym/stemmed offline keyword search + delta sync
    │   ├── localProfile.ts                # On-device Medical ID, emergency number, theme preference & telemetry queue
    │   └── sqliteAdapter.ts               # expo-sqlite v15 async persistence adapter (cards + kv_store)
    ├── engine/
    │   ├── appLogic.ts                    # Strict JSON validator, immediate red-flag detector, router & safe fallback
    │   ├── decisionTree.ts                # Immutable decision-tree state machine (forward, back, restart, terminal, SOS)
    │   ├── modelAdapter.ts                # Pluggable ModelAdapter contract (NoModelAdapter, MockJsonModelAdapter, llama.rn)
    │   └── systemPrompt.ts                # Canonical LANTERN_ROUTER_SYSTEM_PROMPT synced with ml/distil/job_description.json
    └── ui/
        ├── theme.ts                       # OLED Dark (#000000) & Daylight Light (#F2F2F7) design tokens
        ├── components/
        │   ├── Header.tsx                 # Minimal 3-slot header: [Dark/Light pill] [Lantern] [112]
        │   └── EmergencyCallModal.tsx     # Bottom-sheet confirmation modal -> tel:112 / 911 / 999
        └── screens/
            ├── HelpHomeScreen.tsx         # "How can I help?" voice hero, pill input & 2x2 Quick Situations
            ├── DecisionTreeScreen.tsx     # One-step emergency stepper, SOS banner, timer, Do Not accordion & sources
            ├── BrowseFallbackScreen.tsx   # Zero-error fallback & full 50-card searchable category catalog
            └── ProfileSyncScreen.tsx      # 112/911/999 presets, local Medical ID & Offline Knowledge Pack status
```

---

## Quickstart

```bash
cd mobile
npm install

# Re-bundle validated emergency cards from ../data/seed-cards/*.json
npm run bundle:cards

# Verify offline engine end-to-end (catalog, 20 routing benchmarks, strict JSON guard, decision tree, sync, profile)
npm run verify:backend

# Start Expo dev server (or build dev client for native llama.rn)
npm start
# npx expo run:android
# npx expo run:ios
```

### Preview the Interactive UX Prototype in Any Browser
Open [`prototype/lantern-ui.html`](prototype/lantern-ui.html) directly in a browser to click through the OLED Dark / Light Android states.

---

## Plugging in On-Device `llama.rn` Inference

1. Install `llama.rn` and run `npx expo prebuild` (native C++ bindings require an Expo Dev Build via `npx expo run:android` / `npx expo run:ios`, not Expo Go).
2. Implement `ModelAdapter` (`src/engine/modelAdapter.ts`) calling `initLlama({ model: baseGgufPath, lora: adapterGgufPath })` with:
   - `system_prompt`: `LANTERN_ROUTER_SYSTEM_PROMPT` from `src/engine/systemPrompt.ts` (exact parity with `ml/distil/job_description.json`)
   - `temperature: 0`
3. Attach it via `backend.setModelAdapter(adapter)` in `App.tsx` — zero UI changes required.
