# ML & Distil Labs Pipeline (`ml/`) — Person 2

This directory owns fine-tuning the small offline routing model with **Distil Labs** and exporting its LoRA adapter to GGUF for on-device hot-swapping.

## Why Base-Once + LoRA Sync Works Here

Distil Labs trains every student model with LoRA and delivers `model-adapter/` (PEFT LoRA weights + `adapter_config.json`) inside `model.tar` — without duplicating base weights.

- **Base model (downloaded once on phone):** `HuggingFaceTB/SmolLM2-135M-Instruct` quantized to `Q4_K_M.gguf` (~95 MB).
- **Synced adapter (updated regularly):** `model-adapter/` converted to `adapter-vN.gguf` via `llama.cpp`'s `convert_lora_to_gguf.py` (~2–6 MB at `lora_r: 16`).

## Model Choices

| Role | Default | Fallback / Upgrade |
|---|---|---|
| Student (`base.student_model_name`) | `SmolLM2-135M-Instruct` | `gemma-3-270m-it`, `LFM2.5-350M`, or `Qwen3-0.6B` if 135M plateaus on 48 classes |
| Teacher (`base.teacher_model_name`) | `zai.glm-5.3-low-thinking` | `zai.glm-5.3-flash-low-thinking` (faster/cheaper) |
| Judge (`evaluation.llm_as_a_judge_model_name`) | `zai.glm-5.3-low-thinking` | Keep fixed across all runs so scores stay comparable |

## Quick Workflow

1. **Generate the exact system prompt** from `contracts/taxonomy.json` so `ml/distil/job_description.json` stays aligned with the canonical `card_id` slugs.
2. **Build dataset & iterate on Distil Labs** (price every job with `--dry-run` first):
   - Start with Entry C (synthetic generation) or seed rows derived from `contracts/taxonomy.json`.
   - Train `SmolLM2-135M-Instruct` with `output_is_json: true` and `lora_r: 16`.
3. **Download & convert the LoRA adapter to GGUF:**
   ```bash
   ./ml/scripts/export_lora_gguf.sh \
     --tar ./artifacts/model.tar \
     --base-model HuggingFaceTB/SmolLM2-135M-Instruct \
     --llama-cpp-dir ~/git/llama.cpp \
     --out ./artifacts/adapter-v1.gguf
   ```
4. **Publish release** metadata (version, SHA-256, eval score, exact system prompt from `model_client.py`) to ClickHouse `model_releases` and place `adapter-vN.gguf` where `/api/models/{version}/adapter` serves it.

> **Important:** The phone must send the exact same system prompt (`task_description`) and temperature (`0`) used during Distil Labs training/evaluation.
