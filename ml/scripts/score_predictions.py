#!/usr/bin/env python3
"""Deterministic scorer for Distil Labs predictions.jsonl on Lantern emergency routing."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TAXONOMY_PATH = ROOT / "contracts" / "taxonomy.json"


def extract_content(field: Any) -> str:
    if isinstance(field, dict):
        return str(field.get("content", ""))
    if isinstance(field, str):
        return field
    return ""


def parse_card_ids(field: Any) -> tuple[bool, list[str]]:
    s = extract_content(field).strip()
    if not s:
        return False, []
    if s.startswith("```"):
        lines = s.splitlines()
        if len(lines) >= 3:
            s = "\n".join(lines[1:-1]).strip()
    try:
        obj = json.loads(s)
    except json.JSONDecodeError:
        return False, []
    if not isinstance(obj, dict) or "card_ids" not in obj or not isinstance(obj["card_ids"], list):
        return False, []
    if not all(isinstance(x, str) for x in obj["card_ids"]):
        return False, []
    return True, obj["card_ids"]


def set_f1(pred: list[str], gold: list[str]) -> float:
    p, g = set(pred), set(gold)
    if not p and not g:
        return 1.0
    if not p or not g:
        return 0.0
    inter = len(p & g)
    prec = inter / len(p)
    rec = inter / len(g)
    return (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("predictions_jsonl", type=Path)
    parser.add_argument("--show-errors", type=int, default=15)
    args = parser.parse_args()

    with TAXONOMY_PATH.open("r", encoding="utf-8") as fh:
        valid_ids = {c["card_id"] for c in json.load(fh)["cards"]}

    rows: list[dict[str, Any]] = []
    with args.predictions_jsonl.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))

    n = len(rows)
    if n == 0:
        print("Empty predictions file.")
        return 1

    valid_json = 0
    valid_tax_only = 0
    primary_hit = 0
    top1_exact = 0
    set_exact = 0
    f1s: list[float] = []
    missed_by_gold: Counter[str] = Counter()
    errors: list[dict[str, Any]] = []

    for idx, row in enumerate(rows, start=1):
        gold_ok, gold_ids = parse_card_ids(row.get("completion", ""))
        pred_ok, pred_ids = parse_card_ids(row.get("prediction", ""))

        if pred_ok:
            valid_json += 1
            if all(c in valid_ids for c in pred_ids):
                valid_tax_only += 1

        f1 = set_f1(pred_ids, gold_ids) if (pred_ok and gold_ok) else 0.0
        f1s.append(f1)

        is_primary = pred_ok and (
            (not gold_ids and not pred_ids) or (gold_ids and gold_ids[0] in pred_ids)
        )
        is_top1 = pred_ok and (
            (not gold_ids and not pred_ids)
            or (gold_ids and pred_ids and pred_ids[0] == gold_ids[0])
        )
        is_exact = pred_ok and (set(pred_ids) == set(gold_ids))

        if is_primary:
            primary_hit += 1
        else:
            key = gold_ids[0] if gold_ids else "<out-of-scope>"
            missed_by_gold[key] += 1
            prompt_msgs = row.get("prompt", [])
            user_msg = ""
            if isinstance(prompt_msgs, list):
                for m in prompt_msgs:
                    if isinstance(m, dict) and m.get("role") == "user":
                        user_msg = m.get("content", "")
            errors.append(
                {
                    "idx": idx,
                    "user": user_msg[:120],
                    "gold": gold_ids,
                    "pred": pred_ids if pred_ok else extract_content(row.get("prediction"))[:80],
                    "judge_ref_free": row.get("llm-as-a-judge-reference-free"),
                }
            )
        if is_top1:
            top1_exact += 1
        if is_exact:
            set_exact += 1

    summary = {
        "num_rows": n,
        "valid_json_rate": round(valid_json / n, 4),
        "valid_taxonomy_ids_only_rate": round(valid_tax_only / n, 4),
        "primary_card_hit_rate": round(primary_hit / n, 4),
        "top1_exact_rate": round(top1_exact / n, 4),
        "set_exact_rate": round(set_exact / n, 4),
        "macro_set_f1": round(sum(f1s) / n, 4),
        "most_missed_primary_cards": missed_by_gold.most_common(10),
    }
    print(json.dumps(summary, indent=2))

    if errors and args.show_errors > 0:
        print(f"\n--- Primary-card misses ({len(errors)} total, showing up to {args.show_errors}) ---")
        for e in errors[: args.show_errors]:
            print(f"[{e['idx']}] gold={e['gold']} pred={e['pred']} judge={e['judge_ref_free']} | {e['user']!r}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
