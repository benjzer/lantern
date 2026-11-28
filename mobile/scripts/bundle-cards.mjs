/**
 * Bundles all validated emergency cards from ../../data/seed-cards/*.json
 * into mobile/src/data/seedCards.json for 100% offline startup on the phone.
 *
 * Run whenever data/seed-cards/*.json changes:
 *   node mobile/scripts/bundle-cards.mjs
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const repoRoot = path.resolve(__dirname, "..", "..");
const seedCardsDir = path.join(repoRoot, "data", "seed-cards");
const outputDir = path.join(__dirname, "..", "src", "data");
const outputFile = path.join(outputDir, "seedCards.json");

if (!fs.existsSync(seedCardsDir)) {
  console.error(`Seed cards directory not found: ${seedCardsDir}`);
  process.exit(1);
}

const files = fs
  .readdirSync(seedCardsDir)
  .filter((f) => f.endsWith(".json"))
  .sort();

const cards = [];
for (const file of files) {
  const fullPath = path.join(seedCardsDir, file);
  const card = JSON.parse(fs.readFileSync(fullPath, "utf8"));

  if (!card.card_id || !card.decision_tree?.root_node_id) {
    throw new Error(`Invalid card structure in ${file}`);
  }
  if (!card.decision_tree.nodes?.[card.decision_tree.root_node_id]) {
    throw new Error(
      `Missing root_node_id '${card.decision_tree.root_node_id}' in ${file}`
    );
  }
  cards.push(card);
}

fs.mkdirSync(outputDir, { recursive: true });
fs.writeFileSync(outputFile, JSON.stringify(cards, null, 2) + "\n", "utf8");
console.log(`Bundled ${cards.length} offline emergency cards -> ${outputFile}`);
