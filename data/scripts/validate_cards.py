#!/usr/bin/env python3
"""Validate all emergency plan cards and contract examples against schemas, taxonomy, and tree integrity."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "contracts" / "card.schema.json"
TAXONOMY_PATH = ROOT / "contracts" / "taxonomy.json"
EXAMPLES_DIR = ROOT / "contracts" / "examples"
CARDS_DIR = ROOT / "data" / "seed-cards"

CARD_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
NODE_ID_RE = re.compile(r"^[a-z0-9_]+$")

ALLOWED_CARD_KEYS = {
    "card_id",
    "version",
    "title",
    "category",
    "severity",
    "summary",
    "call_emergency_immediately",
    "keywords",
    "do_not",
    "decision_tree",
    "sources",
    "updated_at",
}
REQUIRED_CARD_KEYS = ALLOWED_CARD_KEYS - {"do_not"}
ALLOWED_CATEGORIES = {
    "cardiac_respiratory",
    "trauma_bleeding",
    "medical_acute",
    "environmental_exposure",
    "toxicology_bites",
    "fire_hazmat_electrical",
    "natural_disaster",
    "water_rescue",
    "safety_crisis",
}
ALLOWED_SEVERITIES = {"critical", "high", "moderate"}
ALLOWED_NODE_KEYS = {
    "id",
    "type",
    "headline",
    "instruction",
    "warning",
    "timer_seconds",
    "call_emergency_prompt",
    "options",
}
ALLOWED_OPTION_KEYS = {"label", "next_node_id", "style"}
ALLOWED_STYLES = {"primary", "danger", "secondary"}


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def validate_structural(card: dict, errors: list[str]) -> None:
    keys = set(card.keys())
    missing = REQUIRED_CARD_KEYS - keys
    extra = keys - ALLOWED_CARD_KEYS
    if missing:
        errors.append(f"missing required fields: {sorted(missing)}")
    if extra:
        errors.append(f"unexpected extra fields: {sorted(extra)}")

    cid = card.get("card_id", "")
    if not isinstance(cid, str) or not CARD_ID_RE.match(cid):
        errors.append(f"invalid card_id '{cid}'")
    if not isinstance(card.get("version"), int) or card["version"] < 1:
        errors.append("version must be integer >= 1")
    if card.get("category") not in ALLOWED_CATEGORIES:
        errors.append(f"invalid category '{card.get('category')}'")
    if card.get("severity") not in ALLOWED_SEVERITIES:
        errors.append(f"invalid severity '{card.get('severity')}'")
    if not isinstance(card.get("call_emergency_immediately"), bool):
        errors.append("call_emergency_immediately must be boolean")

    title = card.get("title", "")
    if not isinstance(title, str) or not (3 <= len(title) <= 100):
        errors.append("title must be 3..100 chars")
    summary = card.get("summary", "")
    if not isinstance(summary, str) or not (10 <= len(summary) <= 280):
        errors.append(f"summary must be 10..280 chars (got {len(summary) if isinstance(summary, str) else 'non-str'})")

    keywords = card.get("keywords", [])
    if not isinstance(keywords, list) or len(keywords) < 2:
        errors.append("keywords must be array with >= 2 items")

    sources = card.get("sources", [])
    if not isinstance(sources, list) or len(sources) < 1:
        errors.append("sources must be array with >= 1 item")
    else:
        for src in sources:
            if not isinstance(src, dict) or not src.get("name") or not str(src.get("url", "")).startswith("http"):
                errors.append(f"invalid source entry: {src}")


def validate_tree(card: dict, errors: list[str]) -> None:
    tree = card.get("decision_tree", {})
    if not isinstance(tree, dict) or set(tree.keys()) != {"root_node_id", "nodes"}:
        errors.append("decision_tree must have exact keys {'root_node_id', 'nodes'}")
        return

    root_id = tree.get("root_node_id")
    nodes = tree.get("nodes", {})

    if not root_id or root_id not in nodes:
        errors.append(f"root_node_id '{root_id}' is missing from decision_tree.nodes")
        return

    reachable: set[str] = set()
    stack = [root_id]
    while stack:
        node_id = stack.pop()
        if node_id in reachable:
            continue
        reachable.add(node_id)
        node = nodes[node_id]

        extra_n = set(node.keys()) - ALLOWED_NODE_KEYS
        if extra_n:
            errors.append(f"node '{node_id}' has unexpected fields: {sorted(extra_n)}")
        if not NODE_ID_RE.match(node_id) or node.get("id") != node_id:
            errors.append(f"node key '{node_id}' invalid or mismatches node.id '{node.get('id')}'")

        headline = node.get("headline", "")
        if not isinstance(headline, str) or not (3 <= len(headline) <= 100):
            errors.append(f"node '{node_id}' headline must be 3..100 chars")
        instruction = node.get("instruction", "")
        if not isinstance(instruction, str) or not (5 <= len(instruction) <= 600):
            errors.append(f"node '{node_id}' instruction must be 5..600 chars")
        warning = node.get("warning")
        if warning is not None and (not isinstance(warning, str) or len(warning) > 240):
            errors.append(f"node '{node_id}' warning exceeds 240 chars")

        node_type = node.get("type")
        if node_type not in {"question", "action", "terminal"}:
            errors.append(f"node '{node_id}' has invalid type '{node_type}'")

        options = node.get("options", [])
        if node_type == "terminal" and options:
            errors.append(f"terminal node '{node_id}' should not define outgoing options")
        if node_type in {"question", "action"} and not options:
            errors.append(f"non-terminal node '{node_id}' must define at least one option")

        for opt in options:
            extra_o = set(opt.keys()) - ALLOWED_OPTION_KEYS
            if extra_o:
                errors.append(f"node '{node_id}' option has unexpected fields: {sorted(extra_o)}")
            label = opt.get("label", "")
            if not isinstance(label, str) or not (1 <= len(label) <= 80):
                errors.append(f"node '{node_id}' option label must be 1..80 chars")
            style = opt.get("style", "primary")
            if style not in ALLOWED_STYLES:
                errors.append(f"node '{node_id}' option has invalid style '{style}'")
            nxt = opt.get("next_node_id")
            if nxt not in nodes:
                errors.append(f"node '{node_id}' option '{label}' points to missing node '{nxt}'")
            else:
                stack.append(nxt)

    unreachable = set(nodes.keys()) - reachable
    if unreachable:
        errors.append(f"unreachable nodes in decision tree: {sorted(unreachable)}")


def validate_examples(taxonomy_ids: set[str]) -> int:
    if not EXAMPLES_DIR.exists():
        return 0
    example_errors = 0
    for path in sorted(EXAMPLES_DIR.glob("*.json")):
        try:
            load_json(path)
            print(f"[ OK ] example {path.name}")
        except json.JSONDecodeError as exc:
            print(f"[FAIL] example {path.name}: invalid JSON ({exc})")
            example_errors += 1

    routing_path = EXAMPLES_DIR / "routing-io.examples.jsonl"
    if routing_path.exists():
        with routing_path.open("r", encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, start=1):
                if not line.strip():
                    continue
                row = json.loads(line)
                cids = row.get("output", {}).get("card_ids", [])
                unknown = [c for c in cids if c not in taxonomy_ids]
                if unknown:
                    print(f"[FAIL] {routing_path.name}:{lineno} references unknown card_ids: {unknown}")
                    example_errors += 1
        if example_errors == 0:
            print(f"[ OK ] example {routing_path.name}")
    return example_errors


def main() -> int:
    schema = load_json(SCHEMA_PATH)
    taxonomy = load_json(TAXONOMY_PATH)
    taxonomy_map = {item["card_id"]: item for item in taxonomy["cards"]}
    taxonomy_ids = set(taxonomy_map.keys())

    try:
        import jsonschema  # type: ignore

        validator = jsonschema.Draft202012Validator(schema)
    except ImportError:
        validator = None
        print("[info] jsonschema not installed; running built-in strict schema + graph checks.")

    card_files = sorted(CARDS_DIR.glob("*.json"))
    if not card_files:
        print(f"[error] No card JSON files found in {CARDS_DIR}")
        return 1

    total_errors = 0
    seen_ids: set[str] = set()

    for card_path in card_files:
        errors: list[str] = []
        try:
            card = load_json(card_path)
        except json.JSONDecodeError as exc:
            print(f"[FAIL] {card_path.name}: invalid JSON ({exc})")
            total_errors += 1
            continue

        validate_structural(card, errors)

        if validator is not None:
            for err in sorted(validator.iter_errors(card), key=str):
                errors.append(f"schema: {err.message} (path: {list(err.path)})")

        card_id = card.get("card_id", "")
        if card_path.stem != card_id:
            errors.append(f"filename '{card_path.name}' must match card_id '{card_id}.json'")
        if card_id not in taxonomy_ids:
            errors.append(f"card_id '{card_id}' is not registered in contracts/taxonomy.json")
        else:
            tax_entry = taxonomy_map[card_id]
            if card.get("category") != tax_entry["category"]:
                errors.append(f"category '{card.get('category')}' != taxonomy '{tax_entry['category']}'")
            if card.get("severity") != tax_entry["severity"]:
                errors.append(f"severity '{card.get('severity')}' != taxonomy '{tax_entry['severity']}'")
        if card_id in seen_ids:
            errors.append(f"duplicate card_id '{card_id}'")
        seen_ids.add(card_id)

        validate_tree(card, errors)

        if errors:
            total_errors += len(errors)
            print(f"[FAIL] {card_path.name}")
            for msg in errors:
                print(f"       - {msg}")
        else:
            node_count = len(card["decision_tree"]["nodes"])
            print(f"[ OK ] {card_path.name} (v{card['version']}, {node_count} nodes)")

    total_errors += validate_examples(taxonomy_ids)

    missing_from_seed = sorted(taxonomy_ids - seen_ids)
    print(f"\nValidated {len(card_files)} card file(s); taxonomy coverage: {len(seen_ids)}/{len(taxonomy_ids)} cards.")
    if missing_from_seed:
        print(f"Missing cards ({len(missing_from_seed)}): {missing_from_seed}")
    return 1 if total_errors else 0


if __name__ == "__main__":
    sys.exit(main())
