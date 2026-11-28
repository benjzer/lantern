-- ClickHouse schema for Lantern (Offline Emergency Assistant)
-- Works with both ClickHouse Cloud and local Docker (infra/docker-compose.yml).

CREATE DATABASE IF NOT EXISTS emergency_assistant;

-- 1. Versioned emergency plan cards (ReplacingMergeTree enables clean incremental sync)
CREATE TABLE IF NOT EXISTS emergency_assistant.cards (
    card_id String,
    version UInt32,
    title String,
    category LowCardinality(String),
    severity LowCardinality(String),
    summary String,
    call_emergency_immediately UInt8,
    keywords Array(String),
    card_json String,
    is_deleted UInt8 DEFAULT 0,
    updated_at DateTime64(3, 'UTC')
)
ENGINE = ReplacingMergeTree(version)
ORDER BY (card_id);

-- 2. Distil Labs fine-tuned LoRA adapter releases
CREATE TABLE IF NOT EXISTS emergency_assistant.model_releases (
    adapter_version UInt32,
    distil_slm_id String,
    base_model_id String,
    base_model_gguf_url String,
    base_model_sha256 String,
    adapter_download_url String,
    adapter_sha256 String,
    adapter_size_bytes UInt64,
    lora_rank UInt16,
    eval_score Float32,
    system_prompt String,
    cards_version_trained_on UInt32,
    is_active UInt8 DEFAULT 1,
    created_at DateTime64(3, 'UTC')
)
ENGINE = ReplacingMergeTree(created_at)
ORDER BY (adapter_version);

-- 3. Tavily continuous emergency knowledge & news discoveries
CREATE TABLE IF NOT EXISTS emergency_assistant.knowledge_ingest (
    ingest_id UUID DEFAULT generateUUIDv4(),
    query String,
    source_url String,
    title String,
    snippet String,
    related_card_id Nullable(String),
    status LowCardinality(String) DEFAULT 'new', -- new | drafted | published | ignored
    discovered_at DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = MergeTree()
ORDER BY (discovered_at, status);

-- 4. Anonymized offline triage logs synced back when phones come online
--    Can be exported as Distil Labs traces to continuously improve the student model.
CREATE TABLE IF NOT EXISTS emergency_assistant.triage_telemetry (
    event_id UUID DEFAULT generateUUIDv4(),
    query_text String,
    predicted_card_ids Array(String),
    selected_card_id String,
    adapter_version UInt32,
    latency_ms UInt32,
    created_at DateTime64(3, 'UTC')
)
ENGINE = MergeTree()
ORDER BY (created_at, adapter_version);
