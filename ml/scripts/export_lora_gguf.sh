#!/usr/bin/env bash
set -euo pipefail

# Safely convert a Distil Labs model.tar (containing model-adapter/) into a mobile-ready GGUF LoRA adapter.
# Usage:
#   ./ml/scripts/export_lora_gguf.sh \
#     --tar ./artifacts/model.tar \
#     --base-model HuggingFaceTB/SmolLM2-135M-Instruct \
#     --llama-cpp-dir ~/git/llama.cpp \
#     --out ./artifacts/adapter-v1.gguf

TAR_PATH=""
BASE_MODEL="HuggingFaceTB/SmolLM2-135M-Instruct"
LLAMA_CPP_DIR=""
OUT_FILE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --tar) TAR_PATH="$2"; shift 2 ;;
    --base-model) BASE_MODEL="$2"; shift 2 ;;
    --llama-cpp-dir) LLAMA_CPP_DIR="$2"; shift 2 ;;
    --out) OUT_FILE="$2"; shift 2 ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

if [[ -z "$TAR_PATH" || -z "$LLAMA_CPP_DIR" || -z "$OUT_FILE" ]]; then
  echo "Required flags: --tar <model.tar> --llama-cpp-dir <path/to/llama.cpp> --out <adapter-vN.gguf>" >&2
  exit 1
fi

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

echo "[1/3] Validating and safely extracting $TAR_PATH -> $WORK_DIR"
python3 - "$TAR_PATH" "$WORK_DIR" <<'PY'
import os, sys, tarfile
from pathlib import Path

tar_path = Path(sys.argv[1]).resolve()
work_dir = Path(sys.argv[2]).resolve()

with tarfile.open(tar_path, "r:*") as tf:
    members = tf.getmembers()
    for m in members:
        if m.issym() or m.islnk() or m.isdev() or m.isfifo():
            raise SystemExit(f"Security error: archive contains disallowed special/link entry: {m.name}")
        if not (m.isfile() or m.isdir()):
            raise SystemExit(f"Security error: archive contains unsupported entry type: {m.name}")
        member_path = Path(m.name)
        if member_path.is_absolute() or ".." in member_path.parts:
            raise SystemExit(f"Security error: archive entry escapes extraction directory: {m.name}")
        dest = (work_dir / member_path).resolve()
        if dest != work_dir and work_dir not in dest.parents:
            raise SystemExit(f"Security error: resolved path outside workspace: {m.name}")
    tf.extractall(path=work_dir, members=members, filter="data")
PY

if [[ ! -d "$WORK_DIR/model-adapter" ]]; then
  echo "Error: model-adapter/ not found inside $TAR_PATH" >&2
  exit 1
fi

mkdir -p "$(dirname "$OUT_FILE")"

echo "[2/3] Converting HuggingFace PEFT LoRA adapter to GGUF..."
python3 "$LLAMA_CPP_DIR/convert_lora_to_gguf.py" \
  "$WORK_DIR/model-adapter" \
  --base-model-id "$BASE_MODEL" \
  --outfile "$OUT_FILE" \
  --outtype f16

echo "[3/3] Computing integrity checksum & file size..."
SHA256="$(shasum -a 256 "$OUT_FILE" | awk '{print $1}')"
SIZE_BYTES="$(wc -c < "$OUT_FILE" | tr -d ' ')"

cat <<EOF
Done!
  File:       $OUT_FILE
  Size bytes: $SIZE_BYTES
  SHA-256:    $SHA256
EOF
