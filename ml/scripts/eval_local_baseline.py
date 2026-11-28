#!/usr/bin/env python3
"""Evaluate base SmolLM2-135M-Instruct (and optional LoRA adapter) locally on emergency routing.

Measures:
  1. Greedy JSON generation accuracy (valid JSON, primary card hit, top-1, set F1, latency)
  2. Gold JSON target cross-entropy loss & perplexity
  3. Per-card candidate cross-entropy ranking across all 50 taxonomy card_ids (Top-1, Top-3, MRR)
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

from build_prompt import ROOT, build_system_prompt

DEFAULT_EVAL_FILE = ROOT / "contracts" / "examples" / "routing-io.examples.jsonl"
DEFAULT_MODEL_ID = "HuggingFaceTB/SmolLM2-135M-Instruct"


def pick_device() -> torch.device:
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def parse_predicted_ids(raw_text: str) -> tuple[bool, list[str]]:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3:
            text = "\n".join(lines[1:-1]).strip()
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return False, []
    if not isinstance(obj, dict) or "card_ids" not in obj or not isinstance(obj["card_ids"], list):
        return False, []
    if not all(isinstance(x, str) for x in obj["card_ids"]):
        return False, []
    return True, obj["card_ids"]


def compute_set_f1(pred: list[str], gold: list[str]) -> float:
    p_set, g_set = set(pred), set(gold)
    if not p_set and not g_set:
        return 1.0
    if not p_set or not g_set:
        return 0.0
    inter = len(p_set & g_set)
    prec = inter / len(p_set)
    rec = inter / len(g_set)
    return (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0


@torch.no_grad()
def score_completion_nll(
    model: Any,
    prefix_ids: torch.Tensor,
    completion_ids: torch.Tensor,
    past_key_values: Any = None,
    prefix_last_logits: torch.Tensor | None = None,
) -> tuple[float, float]:
    """Compute (mean_cross_entropy, sum_nll) of completion_ids conditioned on prefix_ids."""
    if completion_ids.numel() == 0:
        return 0.0, 0.0

    # First completion token is predicted by the last prefix logit
    if past_key_values is not None and prefix_last_logits is not None:
        first_loss = F.cross_entropy(
            prefix_last_logits.float(), completion_ids[0].unsqueeze(0), reduction="sum"
        ).item()
        if completion_ids.numel() == 1:
            return first_loss, first_loss

        # Clone/copy cache safely? Simpler and cache-version-agnostic: run full sequence in batches
        # when not using DynamicCache mutation. We only reach here if caller passes immutable cache.
        out = model(
            input_ids=completion_ids[:-1].unsqueeze(0),
            past_key_values=past_key_values,
            use_cache=False,
        )
        rest_logits = out.logits[0].float()
        rest_loss = F.cross_entropy(rest_logits, completion_ids[1:], reduction="sum").item()
        total = first_loss + rest_loss
        return total / completion_ids.numel(), total

    full_ids = torch.cat([prefix_ids, completion_ids], dim=0).unsqueeze(0)
    out = model(input_ids=full_ids, use_cache=False)
    # Logits at positions [prefix_len - 1 .. full_len - 2] predict completion_ids
    plen = prefix_ids.numel()
    logits = out.logits[0, plen - 1 : -1, :].float()
    total = F.cross_entropy(logits, completion_ids, reduction="sum").item()
    return total / completion_ids.numel(), total


@torch.no_grad()
def rank_all_cards_by_nll(
    model: Any,
    tokenizer: Any,
    prefix_ids: torch.Tensor,
    card_ids: list[str],
    batch_size: int = 16,
) -> list[tuple[str, float, float]]:
    """Score every candidate card_id completion `{"card_ids": ["<card_id>"` by mean cross-entropy."""
    device = prefix_ids.device
    open_prefix = tokenizer.encode('{"card_ids": ["', add_special_tokens=False)
    open_tensor = torch.tensor(open_prefix, dtype=torch.long, device=device)
    base_prefix = torch.cat([prefix_ids, open_tensor], dim=0)
    plen = base_prefix.numel()

    # Pre-encode all 50 candidate completions `<card_id>"`
    cand_tensors = [
        torch.tensor(tokenizer.encode(f'{cid}"', add_special_tokens=False), dtype=torch.long, device=device)
        for cid in card_ids
    ]

    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
    results: list[tuple[str, float, float]] = []

    for start in range(0, len(card_ids), batch_size):
        batch_cids = card_ids[start : start + batch_size]
        batch_comps = cand_tensors[start : start + batch_size]
        max_len = plen + max(c.numel() for c in batch_comps)

        input_ids = torch.full((len(batch_comps), max_len), pad_id, dtype=torch.long, device=device)
        attn_mask = torch.zeros((len(batch_comps), max_len), dtype=torch.long, device=device)
        for i, comp in enumerate(batch_comps):
            seq_len = plen + comp.numel()
            input_ids[i, :plen] = base_prefix
            input_ids[i, plen:seq_len] = comp
            attn_mask[i, :seq_len] = 1

        out = model(input_ids=input_ids, attention_mask=attn_mask, use_cache=False)
        logits_all = out.logits.float()

        for i, (cid, comp) in enumerate(zip(batch_cids, batch_comps)):
            clen = comp.numel()
            logits = logits_all[i, plen - 1 : plen - 1 + clen, :]
            total_nll = F.cross_entropy(logits, comp, reduction="sum").item()
            mean_ce = total_nll / clen
            results.append((cid, mean_ce, total_nll))

    results.sort(key=lambda x: x[1])
    return results


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument("--adapter", default=None, help="Optional path to Distil Labs model-adapter/ dir")
    parser.add_argument("--eval-file", type=Path, default=DEFAULT_EVAL_FILE)
    parser.add_argument("--full-prompt", action="store_true", help="Include full summaries in system prompt")
    parser.add_argument("--max-new-tokens", type=int, default=64)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()

    device = pick_device()
    dtype = torch.float16 if device.type in {"mps", "cuda"} else torch.float32
    print(f"Loading {args.model_id} on {device} ({dtype})...")

    tokenizer = AutoTokenizer.from_pretrained(args.model_id)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(args.model_id, dtype=dtype).to(device)
    if args.adapter:
        from peft import PeftModel

        print(f"Applying LoRA adapter from {args.adapter}...")
        model = PeftModel.from_pretrained(model, args.adapter).to(device)
    model.eval()

    system_prompt, card_ids = build_system_prompt(compact=not args.full_prompt)
    valid_card_set = set(card_ids)
    sys_tokens = len(tokenizer.encode(system_prompt, add_special_tokens=False))
    prompt_mode = "full" if args.full_prompt else "compact"
    print(f"System prompt ({prompt_mode}): {len(card_ids)} cards, {sys_tokens} tokens.\n")

    rows: list[dict[str, Any]] = []
    with args.eval_file.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))

    gen_valid_json = 0
    gen_valid_ids_only = 0
    gen_primary_hit = 0
    gen_top1_exact = 0
    gen_set_exact = 0
    gen_f1s: list[float] = []
    gen_latencies_ms: list[float] = []

    gold_target_ces: list[float] = []
    rank_top1 = 0
    rank_top3 = 0
    rank_top5 = 0
    rank_mrrs: list[float] = []
    gold_card_ces: list[float] = []
    nongold_card_ces: list[float] = []
    emergency_rows = 0

    per_row_report: list[dict[str, Any]] = []

    for idx, row in enumerate(rows, start=1):
        user_text = row["input"]
        gold_ids: list[str] = row["output"]["card_ids"]
        gold_json = json.dumps({"card_ids": gold_ids})

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ]
        try:
            prompt_text = tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
        except TypeError:
            prompt_text = tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
        prefix_ids = torch.tensor(
            tokenizer.encode(prompt_text, add_special_tokens=False),
            dtype=torch.long,
            device=device,
        )

        # 1. Greedy generation
        t0 = time.perf_counter()
        gen_out = model.generate(
            input_ids=prefix_ids.unsqueeze(0),
            max_new_tokens=args.max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.pad_token_id,
        )
        latency_ms = (time.perf_counter() - t0) * 1000.0
        gen_latencies_ms.append(latency_ms)

        new_tokens = gen_out[0, prefix_ids.numel() :]
        raw_pred = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        is_json, pred_ids = parse_predicted_ids(raw_pred)

        if is_json:
            gen_valid_json += 1
            if all(c in valid_card_set for c in pred_ids):
                gen_valid_ids_only += 1

        f1 = compute_set_f1(pred_ids, gold_ids) if is_json else 0.0
        gen_f1s.append(f1)

        if is_json and set(pred_ids) == set(gold_ids):
            gen_set_exact += 1
        if is_json and (
            (not gold_ids and not pred_ids) or (gold_ids and pred_ids and pred_ids[0] == gold_ids[0])
        ):
            gen_top1_exact += 1
        if is_json and ((not gold_ids and not pred_ids) or (gold_ids and gold_ids[0] in pred_ids)):
            gen_primary_hit += 1

        # 2. Cross-entropy loss on full gold JSON target
        gold_comp_ids = torch.tensor(
            tokenizer.encode(gold_json, add_special_tokens=False),
            dtype=torch.long,
            device=device,
        )
        target_ce, _ = score_completion_nll(model, prefix_ids, gold_comp_ids)
        gold_target_ces.append(target_ce)

        # 3. Per-card likelihood ranking across all 50 cards (for emergency rows)
        rank_info: dict[str, Any] = {}
        if gold_ids:
            emergency_rows += 1
            ranked = rank_all_cards_by_nll(
                model, tokenizer, prefix_ids, card_ids, batch_size=args.batch_size
            )
            ranked_ids = [cid for cid, _, _ in ranked]
            ce_map = {cid: ce for cid, ce, _ in ranked}

            primary_gold = gold_ids[0]
            rank_pos = ranked_ids.index(primary_gold) + 1
            if rank_pos == 1:
                rank_top1 += 1
            if rank_pos <= 3:
                rank_top3 += 1
            if rank_pos <= 5:
                rank_top5 += 1
            rank_mrrs.append(1.0 / rank_pos)

            g_set = set(gold_ids)
            gold_card_ces.extend(ce_map[c] for c in gold_ids if c in ce_map)
            nongold_card_ces.extend(ce for cid, ce in ce_map.items() if cid not in g_set)

            rank_info = {
                "primary_gold_rank": rank_pos,
                "primary_gold_ce": round(ce_map[primary_gold], 4),
                "top3_by_likelihood": [(cid, round(ce, 4)) for cid, ce, _ in ranked[:3]],
            }

        row_summary = {
            "idx": idx,
            "input": user_text,
            "gold_ids": gold_ids,
            "raw_pred": raw_pred,
            "parsed_ids": pred_ids if is_json else None,
            "gold_json_ce": round(target_ce, 4),
            "latency_ms": round(latency_ms, 1),
            **rank_info,
        }
        per_row_report.append(row_summary)

        rank_str = f"rank={rank_info['primary_gold_rank']}/50 top1={rank_info['top3_by_likelihood'][0][0]}" if rank_info else "out-of-scope"
        print(
            f"[{idx:02d}/{len(rows)}] gold={gold_ids} | gen={raw_pred[:60]!r} | "
            f"json_CE={target_ce:.2f} | {rank_str}"
        )

    n = len(rows)
    mean_target_ce = sum(gold_target_ces) / n
    mean_gold_ce = sum(gold_card_ces) / len(gold_card_ces)
    mean_nongold_ce = sum(nongold_card_ces) / len(nongold_card_ces)

    summary = {
        "model_id": args.model_id,
        "adapter": args.adapter,
        "device": str(device),
        "num_examples": n,
        "system_prompt_tokens": sys_tokens,
        "generation": {
            "valid_json_rate": round(gen_valid_json / n, 4),
            "valid_taxonomy_ids_only_rate": round(gen_valid_ids_only / n, 4),
            "primary_card_hit_rate": round(gen_primary_hit / n, 4),
            "top1_exact_rate": round(gen_top1_exact / n, 4),
            "set_exact_rate": round(gen_set_exact / n, 4),
            "macro_set_f1": round(sum(gen_f1s) / n, 4),
            "median_latency_ms": round(sorted(gen_latencies_ms)[n // 2], 1),
        },
        "cross_entropy_and_likelihood": {
            "mean_gold_json_cross_entropy": round(mean_target_ce, 4),
            "gold_json_perplexity": round(math.exp(min(mean_target_ce, 20.0)), 3),
            "emergency_examples": emergency_rows,
            "likelihood_top1_acc": round(rank_top1 / emergency_rows, 4),
            "likelihood_top3_recall": round(rank_top3 / emergency_rows, 4),
            "likelihood_top5_recall": round(rank_top5 / emergency_rows, 4),
            "likelihood_mrr": round(sum(rank_mrrs) / emergency_rows, 4),
            "mean_gold_card_ce": round(mean_gold_ce, 4),
            "mean_nongold_card_ce": round(mean_nongold_ce, 4),
            "ce_margin_nongold_minus_gold": round(mean_nongold_ce - mean_gold_ce, 4),
        },
        "rows": per_row_report,
    }

    print("\n================ SUMMARY ================")
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, indent=2))

    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        with args.out_json.open("w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
            fh.write("\n")
        print(f"\nSaved detailed report to {args.out_json}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
