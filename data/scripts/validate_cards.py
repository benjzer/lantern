#!/usr/bin/env python3
"""Validate all emergency plan cards against schema, taxonomy, and decision-tree integrity."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "contracts" / "card.schema.json"
TAXONOMY_PATH = ROOT / "contracts" / "taxonomy.json"
CARDS_DIR = ROOT / "data" / "seed-cards"


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def validate_tree(card: dict, errors: list[str]) -> None:
    tree = card.get("decision_tree", {})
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

        if node.get("id") != node_id:
            errors.append(f"node key '{node_id}' does not match node.id '{node.get('id')}'")

        node_type = node.get("type")
        options = node.get("options", [])
        if node_type == "terminal" and options:
            errors.append(f"terminal node '{node_id}' should not define outgoing options")
        if node_type in {"question", "action"} and not options:
            errors.append(f"non-terminal node '{node_id}' must define at least one option")

        for opt in options:
            nxt = opt.get("next_node_id")
            if nxt not in nodes:
                errors.append(f"node '{node_id}' option '{opt.get('label')}' points to missing node '{nxt}'")
            else:
                stack.append(nxt)

    unreachable = set(nodes.keys()) - reachable
    if unreachable:
        errors.append(f"unreachable nodes in decision tree: {sorted(unreachable)}")


def main() -> int:
    schema = load_json(SCHEMA_PATH)
    taxonomy = load_json(TAXONOMY_PATH)
    taxonomy_ids = {item["card_id"] for item in taxonomy["cards"]}

    try:
        import jsonschema  # type: ignore

        validator = jsonschema.Draft202012Validator(schema)
    except ImportError:
        validator = None
        print("[warn] jsonschema not installed; running structural + graph validation only.")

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

        if validator is not None:
            for err in sorted(validator.iter_errors(card), key=str):
                errors.append(f"schema: {err.message} (path: {list(err.path)})")

        card_id = card.get("card_id", "")
        if card_path.stem != card_id:
            errors.append(f"filename '{card_path.name}' must match card_id '{card_id}.json'")
        if card_id not in taxonomy_ids:
            errors.append(f"card_id '{card_id}' is not registered in contracts/taxonomy.json")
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

    covered = len(seen_ids)
    total_tax = len(taxonomy_ids)
    print(f"\nValidated {len(card_files)} card file(s); taxonomy coverage: {covered}/{total_tax} cards.")
    return 1 if total_errors else 0


if __name__ == "__main__":
    sys.exit(main())
