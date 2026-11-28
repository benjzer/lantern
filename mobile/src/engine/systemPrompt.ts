/**
 * Canonical Lantern emergency-router system prompt.
 *
 * Parity rule: This prompt MUST stay byte-for-byte identical to:
 *   - ml/distil/job_description.json ("task_description")
 *   - ml/scripts/build_prompt.py (compact mode, default)
 *
 * When integrating llama.rn via ModelAdapter, pass LANTERN_ROUTER_SYSTEM_PROMPT
 * as the system message with temperature = 0.
 */

export const CANONICAL_CARD_IDS = [
  "cpr-adult-unresponsive",
  "cpr-child-infant",
  "choking-adult-child",
  "choking-infant",
  "heart-attack-chest-pain",
  "asthma-severe-breathing",
  "recovery-position-unconscious",
  "severe-bleeding-control",
  "penetrating-chest-wound",
  "amputation-first-aid",
  "head-injury-concussion",
  "spinal-neck-injury",
  "fracture-dislocation",
  "burns-thermal",
  "eye-injury-chemical-foreign",
  "nosebleed-severe",
  "shock-circulatory",
  "crush-injury-trapped-limb",
  "anaphylaxis-allergic-reaction",
  "stroke-fast-assessment",
  "seizure-first-aid",
  "diabetic-hypoglycemia",
  "fainting-syncope",
  "emergency-childbirth",
  "severe-dehydration-vomiting",
  "heatstroke-hyperthermia",
  "hypothermia-cold-exposure",
  "frostbite-cold-injury",
  "lightning-strike-injury",
  "altitude-sickness-severe",
  "opioid-overdose-naloxone",
  "poisoning-ingestion",
  "carbon-monoxide-poisoning",
  "chemical-skin-burn",
  "snakebite-venomous",
  "animal-bite-rabies-risk",
  "marine-sting-jellyfish",
  "venomous-spider-scorpion-sting",
  "building-fire-evacuation",
  "electrical-shock-electrocution",
  "gas-leak-explosion-risk",
  "hazmat-spill-shelter-in-place",
  "earthquake-drop-cover-hold",
  "wildfire-evacuation-smoke",
  "flash-flood-rising-water",
  "tornado-severe-wind",
  "drowning-water-rescue",
  "vehicle-crash-scene-safety",
  "active-threat-run-hide-fight",
  "acute-panic-mental-crisis",
] as const;

export function buildLanternSystemPrompt(
  cardIds: readonly string[] = CANONICAL_CARD_IDS
): string {
  const catalogBlock =
    "Valid card_ids:\n" + cardIds.map((cid) => `- ${cid}`).join("\n");

  return (
    "You are an offline first-response emergency router. " +
    "Given a user's description of a situation, output ONLY a valid JSON object of the exact form " +
    '{"card_ids": ["<id1>", ...]} containing 1 to 3 matching card_ids from the list below, ' +
    "ordered from most urgent/relevant to least. " +
    "Return only 1 card when a single card covers the situation; add a 2nd or 3rd card ONLY when " +
    "the user explicitly describes an additional distinct emergency. " +
    "Use ONLY exact card_ids from this list. " +
    'If the input is clearly not an emergency, return {"card_ids": []}.\n\n' +
    catalogBlock
  );
}

export const LANTERN_ROUTER_SYSTEM_PROMPT = buildLanternSystemPrompt();
