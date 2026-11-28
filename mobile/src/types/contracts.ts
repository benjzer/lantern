/**
 * Shared TypeScript contracts mirroring:
 * - contracts/card.schema.json
 * - contracts/sync.openapi.yaml
 */

export type EmergencyCategory =
  | "cardiac_respiratory"
  | "trauma_bleeding"
  | "medical_acute"
  | "environmental_exposure"
  | "toxicology_bites"
  | "fire_hazmat_electrical"
  | "natural_disaster"
  | "water_rescue"
  | "safety_crisis";

export type EmergencySeverity = "critical" | "high" | "moderate";

export interface DecisionOption {
  label: string;
  next_node_id: string;
  style?: "primary" | "danger" | "secondary";
}

export interface DecisionNode {
  id: string;
  type: "question" | "action" | "terminal";
  headline: string;
  instruction: string;
  warning?: string;
  timer_seconds?: number;
  call_emergency_prompt?: boolean;
  options?: DecisionOption[];
}

export interface CardSource {
  name: string;
  url: string;
  retrieved_at?: string;
}

export interface EmergencyPlanCard {
  card_id: string;
  version: number;
  title: string;
  category: EmergencyCategory;
  severity: EmergencySeverity;
  summary: string;
  call_emergency_immediately: boolean;
  keywords: string[];
  do_not?: string[];
  decision_tree: {
    root_node_id: string;
    nodes: Record<string, DecisionNode>;
  };
  sources: CardSource[];
  updated_at: string;
}

export interface ModelRelease {
  adapter_version: number;
  distil_slm_id?: string;
  base_model_id: string;
  base_model_gguf_url: string;
  base_model_sha256: string;
  adapter_download_url: string;
  adapter_sha256: string;
  adapter_size_bytes: number;
  lora_rank?: number;
  eval_score?: number;
  system_prompt: string;
  cards_version_trained_on: number;
  created_at: string;
}

export interface SyncResponse {
  server_time: string;
  latest_cards_version: number;
  updated_cards: EmergencyPlanCard[];
  deleted_card_ids: string[];
  adapter_update_available: boolean;
  latest_model: ModelRelease | null;
}

export interface RoutingModelOutput {
  card_ids: string[];
}
