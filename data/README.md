# Emergency Plan Cards (`data/`)

This directory holds the curated English first-response emergency cards (`data/seed-cards/*.json`) and the validation script (`data/scripts/validate_cards.py`).

## Authoring Rules

1. **One JSON file per card:** Name each file `<card_id>.json`, matching an entry in [`contracts/taxonomy.json`](../contracts/taxonomy.json).
2. **Design for panic:** Keep `headline` under 6 words and `instruction` short, concrete, and scannable with shaking hands.
3. **Always prioritize scene safety & emergency services:** Put scene safety first and set `call_emergency_immediately: true` for life-threatening situations.
4. **No dangling transitions:** Every `next_node_id` must exist in `decision_tree.nodes`, and every non-terminal node must have at least one option.
5. **Cite authoritative sources:** Use Red Cross, AHA, WHO, CDC, NHS, or FEMA guidance URLs.

## Validate Cards

```bash
python3 data/scripts/validate_cards.py
```

The validator checks JSON Schema compliance (when `jsonschema` is installed, plus built-in structural checks), taxonomy membership, and decision-tree graph integrity (reachable nodes, valid transitions, terminal nodes).
