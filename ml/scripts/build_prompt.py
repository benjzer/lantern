#!/usr/bin/env python3
"""Build the canonical Lantern emergency-router system prompt from contracts/taxonomy.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TAXONOMY_PATH = ROOT / "contracts" / "taxonomy.json"
JOB_DESC_PATH = ROOT / "ml" / "distil" / "job_description.json"


def build_system_prompt(
    taxonomy_path: Path = TAXONOMY_PATH, compact: bool = True
) -> tuple[str, list[str]]:
    with taxonomy_path.open("r", encoding="utf-8") as fh:
        taxonomy = json.load(fh)

    cards = taxonomy["cards"]
    card_ids = [c["card_id"] for c in cards]

    if compact:
        catalog_block = "Valid card_ids:\n" + "\n".join(f"- {cid}" for cid in card_ids)
    else:
        catalog_block = "Emergency card catalog:\n" + "\n".join(
            f"- {c['card_id']}: {c['summary']}" for c in cards
        )

    prompt = (
        "You are an offline first-response emergency router. "
        "Given a user's description of a situation, output ONLY a valid JSON object of the exact form "
        '{"card_ids": ["<id1>", ...]} containing 1 to 3 matching card_ids from the list below, '
        "ordered from most urgent/relevant to least. "
        "Return only 1 card when a single card covers the situation; add a 2nd or 3rd card ONLY when "
        "the user explicitly describes an additional distinct emergency. "
        "Use ONLY exact card_ids from this list. "
        'If the input is clearly not an emergency, return {"card_ids": []}.\n\n'
        + catalog_block
    )
    return prompt, card_ids


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--full",
        action="store_true",
        help="Include full 1-line summaries (longer prompt) instead of compact slug-only list.",
    )
    parser.add_argument(
        "--write-job-description",
        action="store_true",
        help="Update ml/distil/job_description.json task_description in place.",
    )
    args = parser.parse_args()

    prompt, card_ids = build_system_prompt(compact=not args.full)
    mode = "full" if args.full else "compact"
    print(f"Built {mode} system prompt for {len(card_ids)} cards ({len(prompt)} chars).")

    if args.write_job_description:
        with JOB_DESC_PATH.open("r", encoding="utf-8") as fh:
            job_desc = json.load(fh)
        job_desc["task_description"] = prompt
        with JOB_DESC_PATH.open("w", encoding="utf-8") as fh:
            json.dump(job_desc, fh, indent=2)
            fh.write("\n")
        print(f"Updated {JOB_DESC_PATH}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
