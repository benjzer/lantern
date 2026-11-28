/**
 * Pure, immutable state machine for navigating any EmergencyPlanCard decision tree.
 * Supports forward branching, Back history, Restart, terminal detection, and
 * emergency-call prompt checks.
 */

import type { DecisionNode, EmergencyPlanCard } from "../types/contracts";

export interface TreeSession {
  card: EmergencyPlanCard;
  currentNodeId: string;
  history: string[];
  startedAt: number;
}

export function createTreeSession(card: EmergencyPlanCard): TreeSession {
  const rootId = card.decision_tree.root_node_id;
  if (!card.decision_tree.nodes[rootId]) {
    throw new Error(
      `Card '${card.card_id}' is missing root_node_id '${rootId}'`
    );
  }
  return {
    card,
    currentNodeId: rootId,
    history: [rootId],
    startedAt: Date.now(),
  };
}

export function getCurrentNode(session: TreeSession): DecisionNode {
  const node = session.card.decision_tree.nodes[session.currentNodeId];
  if (!node) {
    return session.card.decision_tree.nodes[
      session.card.decision_tree.root_node_id
    ];
  }
  return node;
}

export function selectOption(
  session: TreeSession,
  nextNodeId: string
): TreeSession {
  if (!session.card.decision_tree.nodes[nextNodeId]) {
    return session;
  }
  return {
    ...session,
    currentNodeId: nextNodeId,
    history: [...session.history, nextNodeId],
  };
}

export function canGoBack(session: TreeSession): boolean {
  return session.history.length > 1;
}

export function goBack(session: TreeSession): TreeSession {
  if (!canGoBack(session)) return session;
  const nextHistory = session.history.slice(0, -1);
  return {
    ...session,
    currentNodeId: nextHistory[nextHistory.length - 1],
    history: nextHistory,
  };
}

export function restartTree(session: TreeSession): TreeSession {
  return createTreeSession(session.card);
}

export function isTerminalNode(session: TreeSession): boolean {
  const node = getCurrentNode(session);
  return (
    node.type === "terminal" || !node.options || node.options.length === 0
  );
}

export function shouldPromptEmergencyCall(session: TreeSession): boolean {
  const node = getCurrentNode(session);
  return Boolean(
    session.card.call_emergency_immediately || node.call_emergency_prompt
  );
}

export function getStepNumber(session: TreeSession): number {
  return session.history.length;
}
