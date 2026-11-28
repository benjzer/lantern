# Offline Mobile App (`mobile/`) — Person 1

Offline-first mobile app built with **React Native (Expo Dev Build) + TypeScript**, running local LLM inference via **`llama.rn`** (`llama.cpp` bindings) and local card storage via **`expo-sqlite`** (with FTS5 keyword fallback).

## Why Expo + `llama.rn`

- **True Base-Once + LoRA Hot-Swap:** `llama.rn`'s `initLlama({ model: baseGgufPath, lora: adapterGgufPath })` natively loads the ~95 MB base `SmolLM2-135M-Instruct-Q4_K_M.gguf` once and swaps in tiny (~2–6 MB) Distil Labs LoRA `.gguf` adapters on sync.
- **100% Offline in Airplane Mode:** All cards, decision trees, base weights, and LoRA adapters live on-device.
- **Safety Fallback:** SQLite FTS5 keyword search runs in parallel or if the model returns an unknown `card_id`, ensuring the responder always reaches a valid emergency card within milliseconds.

## Bootstrap (Hour 1)

```bash
cd mobile
npx create-expo-app@latest . --template blank-typescript
npx expo install expo-sqlite expo-file-system expo-crypto
npm install llama.rn
npx expo prebuild
```

> Note: `llama.rn` uses native C++ bindings, so run on a physical phone via **Expo Dev Build** (`npx expo run:ios` or `npx expo run:android`), not Expo Go.

## Planned Modules

- `src/types/contracts.ts` — Shared TypeScript types matching `contracts/card.schema.json` and `contracts/sync.openapi.yaml` (already created).
- `src/inference/` — `llama.rn` wrapper (loads base GGUF + active LoRA GGUF, uses exact training `system_prompt` and `temperature: 0`) + SQLite FTS5 fallback.
- `src/sync/` — Calls `GET /api/sync?cards_version=X&adapter_version=Y`, verifies SHA-256 checksums, stores delta cards in SQLite, downloads updated `adapter-vN.gguf` only when newer.
- `src/ui/` — High-contrast panic-friendly UI:
  - Large free-text input + OS offline voice dictation support
  - Persistent red `Call 911 / 112` button + medical disclaimer
  - Interactive decision-tree stepper with big tap targets & optional timers (e.g., 2-min CPR cycle)
  - Status pill: `Offline Ready · Cards vN · Adapter vM`
