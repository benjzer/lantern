/**
 * Pluggable inference adapter contract for Lantern.
 *
 * Right now (model-less offline phase), NoModelAdapter is active and AppLogic
 * routes queries deterministically via OfflineCardStore.
 * When your ML partner finishes the Distil Labs GGUF adapter, drop in a
 * LlamaRnModelAdapter implementing this exact interface — zero UI changes needed.
 */

export interface ModelAdapter {
  readonly name: string;
  readonly adapterVersion: number;
  isReady(): boolean;
  /**
   * Returns raw text from the on-device LLM. Expected to be strict JSON:
   *   {"card_ids": ["<canonical-card-id>", ...]}
   */
  predictRawJson(userMessage: string): Promise<string>;
}

/**
 * Default adapter while running the offline app without an LLM loaded.
 */
export class NoModelAdapter implements ModelAdapter {
  readonly name = "offline-no-model";
  readonly adapterVersion = 0;

  isReady(): boolean {
    return false;
  }

  async predictRawJson(): Promise<string> {
    return "";
  }
}

/**
 * Deterministic mock adapter for testing valid JSON routing AND invalid JSON fallback.
 */
export class MockJsonModelAdapter implements ModelAdapter {
  readonly name: string;
  readonly adapterVersion: number;
  private responder: (userMessage: string) => string;

  constructor(
    responder: (userMessage: string) => string,
    name = "mock-json-model",
    adapterVersion = 1
  ) {
    this.responder = responder;
    this.name = name;
    this.adapterVersion = adapterVersion;
  }

  isReady(): boolean {
    return true;
  }

  async predictRawJson(userMessage: string): Promise<string> {
    return this.responder(userMessage);
  }
}
