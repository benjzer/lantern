import React, { useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import * as Haptics from "expo-haptics";
import type { EmergencyPlanCard } from "../../types/contracts";
import {
  canGoBack,
  createTreeSession,
  getCurrentNode,
  getStepNumber,
  goBack,
  isTerminalNode,
  restartTree,
  selectOption,
  shouldPromptEmergencyCall,
  type TreeSession,
} from "../../engine/decisionTree";
import type { LanternTheme } from "../theme";

interface DecisionTreeScreenProps {
  theme: LanternTheme;
  matchedCards: EmergencyPlanCard[];
  initialCard: EmergencyPlanCard;
  emergencyNumber: string;
  onExit: () => void;
  onPressEmergency: () => void;
  onSwitchCard: (card: EmergencyPlanCard) => void;
}

function formatSeconds(total: number): string {
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${s < 10 ? "0" : ""}${s}`;
}

export function DecisionTreeScreen({
  theme,
  matchedCards,
  initialCard,
  emergencyNumber,
  onExit,
  onPressEmergency,
  onSwitchCard,
}: DecisionTreeScreenProps) {
  const [session, setSession] = useState<TreeSession>(() =>
    createTreeSession(initialCard)
  );
  const [showDoNot, setShowDoNot] = useState(false);

  const node = getCurrentNode(session);
  const terminal = isTerminalNode(session);
  const showSos = shouldPromptEmergencyCall(session);
  const stepNum = getStepNumber(session);

  // Reset tree session whenever active card changes
  useEffect(() => {
    setSession(createTreeSession(initialCard));
    setShowDoNot(false);
  }, [initialCard.card_id]);

  // Countdown timer for nodes with timer_seconds (e.g., 120s CPR cycle)
  const [remainingSec, setRemainingSec] = useState<number>(
    node.timer_seconds ?? 0
  );
  const [timerRunning, setTimerRunning] = useState(false);

  useEffect(() => {
    setRemainingSec(node.timer_seconds ?? 0);
    setTimerRunning(false);
  }, [node.id, node.timer_seconds]);

  useEffect(() => {
    if (!timerRunning || remainingSec <= 0) return;
    const id = setInterval(() => {
      setRemainingSec((prev) => {
        if (prev <= 1) {
          setTimerRunning(false);
          Haptics.notificationAsync(
            Haptics.NotificationFeedbackType.Success
          ).catch(() => {});
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [timerRunning, remainingSec]);

  const handleBack = () => {
    Haptics.selectionAsync().catch(() => {});
    if (canGoBack(session)) {
      setSession((s) => goBack(s));
    } else {
      onExit();
    }
  };

  const handleOption = (nextNodeId: string) => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => {});
    setSession((s) => selectOption(s, nextNodeId));
  };

  return (
    <ScrollView
      contentContainerStyle={styles.container}
      showsVerticalScrollIndicator={false}
    >
      {/* Top Navigation Row */}
      <View style={styles.navRow}>
        <Pressable onPress={handleBack} style={styles.navBtn} hitSlop={10}>
          <Ionicons name="chevron-back" size={18} color={theme.blue} />
          <Text style={[styles.navText, { color: theme.blue }]}>
            {canGoBack(session) ? "Back" : "New"}
          </Text>
        </Pressable>

        <Text style={[styles.stepPill, { color: theme.text2 }]}>
          Step {stepNum}
        </Text>

        {canGoBack(session) ? (
          <Pressable
            onPress={() => setSession((s) => restartTree(s))}
            hitSlop={10}
          >
            <Text style={[styles.navText, { color: theme.text2 }]}>
              Restart
            </Text>
          </Pressable>
        ) : (
          <View style={{ width: 52 }} />
        )}
      </View>

      {/* Multi-card switcher pills when more than 1 card matched */}
      {matchedCards.length > 1 && (
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.switcherRow}
        >
          {matchedCards.map((c) => {
            const active = c.card_id === session.card.card_id;
            return (
              <Pressable
                key={c.card_id}
                onPress={() => onSwitchCard(c)}
                style={[
                  styles.switcherPill,
                  {
                    backgroundColor: active ? theme.blue : theme.surface,
                    borderColor: active ? theme.blue : theme.border,
                  },
                ]}
              >
                <Text
                  numberOfLines={1}
                  style={[
                    styles.switcherText,
                    { color: active ? "#FFFFFF" : theme.text },
                  ]}
                >
                  {c.title}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>
      )}

      {/* Refined Apple Emergency SOS Banner */}
      {showSos && (
        <Pressable
          onPress={onPressEmergency}
          style={({ pressed }) => [
            styles.sosBanner,
            { backgroundColor: theme.red, opacity: pressed ? 0.88 : 1 },
          ]}
        >
          <View style={styles.sosBannerLeft}>
            <Ionicons name="call" size={18} color="#FFFFFF" />
            <Text style={styles.sosBannerText}>
              Call {emergencyNumber} immediately
            </Text>
          </View>
          <Ionicons name="chevron-forward" size={16} color="#FFFFFF" />
        </Pressable>
      )}

      {/* Card Title Subtitle */}
      <Text style={[styles.cardMeta, { color: theme.text2 }]}>
        {session.card.title}
      </Text>

      {/* Focused Step Card */}
      <View
        style={[
          styles.stepCard,
          { backgroundColor: theme.surface, borderColor: theme.border },
        ]}
      >
        {terminal && (
          <View
            style={[styles.terminalBadge, { backgroundColor: theme.greenSoft }]}
          >
            <Ionicons name="checkmark-circle" size={14} color={theme.green} />
            <Text style={[styles.terminalText, { color: theme.green }]}>
              Action Complete · Keep Monitoring
            </Text>
          </View>
        )}

        <Text style={[styles.headline, { color: theme.text }]}>
          {node.headline}
        </Text>
        <Text style={[styles.instruction, { color: theme.text2 }]}>
          {node.instruction}
        </Text>

        {/* Optional Warning Callout */}
        {!!node.warning && (
          <View
            style={[styles.warningBox, { backgroundColor: theme.amberSoft }]}
          >
            <Ionicons name="warning" size={16} color={theme.amber} />
            <Text style={[styles.warningText, { color: theme.text }]}>
              {node.warning}
            </Text>
          </View>
        )}

        {/* Optional Interactive Countdown Timer */}
        {!!node.timer_seconds && (
          <View
            style={[styles.timerBox, { backgroundColor: theme.surface2 }]}
          >
            <View>
              <Text style={[styles.timerLabel, { color: theme.text2 }]}>
                Timer
              </Text>
              <Text style={[styles.timerValue, { color: theme.text }]}>
                {formatSeconds(remainingSec)}
              </Text>
            </View>
            <View style={styles.timerActions}>
              <Pressable
                onPress={() => {
                  if (remainingSec === 0) setRemainingSec(node.timer_seconds!);
                  setTimerRunning((r) => !r);
                }}
                style={[styles.timerBtn, { backgroundColor: theme.blue }]}
              >
                <Text style={styles.timerBtnText}>
                  {timerRunning
                    ? "Pause"
                    : remainingSec === 0
                    ? "Restart"
                    : "Start"}
                </Text>
              </Pressable>
              <Pressable
                onPress={() => {
                  setTimerRunning(false);
                  setRemainingSec(node.timer_seconds!);
                }}
                style={[styles.timerResetBtn, { backgroundColor: theme.surface3 }]}
              >
                <Ionicons name="refresh" size={16} color={theme.text} />
              </Pressable>
            </View>
          </View>
        )}
      </View>

      {/* Large Thumb-Friendly Decision Options */}
      {!terminal && node.options && node.options.length > 0 && (
        <View style={styles.optionsStack}>
          {node.options.map((opt) => {
            const isDanger = opt.style === "danger";
            const isPrimary = !opt.style || opt.style === "primary";
            const bg = isDanger
              ? theme.red
              : isPrimary
              ? theme.blue
              : theme.surface;
            const fg = isDanger || isPrimary ? "#FFFFFF" : theme.text;

            return (
              <Pressable
                key={`${opt.next_node_id}-${opt.label}`}
                onPress={() => handleOption(opt.next_node_id)}
                style={({ pressed }) => [
                  styles.optionBtn,
                  {
                    backgroundColor: bg,
                    borderColor: isDanger || isPrimary ? bg : theme.border,
                    opacity: pressed ? 0.82 : 1,
                  },
                ]}
              >
                <Text style={[styles.optionText, { color: fg }]}>
                  {opt.label}
                </Text>
              </Pressable>
            );
          })}
        </View>
      )}

      {/* Terminal Actions */}
      {terminal && (
        <View style={styles.optionsStack}>
          <Pressable
            onPress={() => setSession((s) => restartTree(s))}
            style={({ pressed }) => [
              styles.optionBtn,
              {
                backgroundColor: theme.surface,
                borderColor: theme.border,
                opacity: pressed ? 0.8 : 1,
              },
            ]}
          >
            <Text style={[styles.optionText, { color: theme.text }]}>
              Review Steps Again
            </Text>
          </Pressable>
          <Pressable
            onPress={onExit}
            style={({ pressed }) => [
              styles.optionBtn,
              {
                backgroundColor: theme.blue,
                borderColor: theme.blue,
                opacity: pressed ? 0.85 : 1,
              },
            ]}
          >
            <Text style={[styles.optionText, { color: "#FFFFFF" }]}>
              Done · Back to Help
            </Text>
          </Pressable>
        </View>
      )}

      {/* Collapsible "Do Not" Safety Warnings */}
      {session.card.do_not && session.card.do_not.length > 0 && (
        <View
          style={[
            styles.doNotCard,
            { backgroundColor: theme.surface, borderColor: theme.border },
          ]}
        >
          <Pressable
            onPress={() => setShowDoNot((v) => !v)}
            style={styles.doNotHeader}
          >
            <View style={styles.doNotHeaderLeft}>
              <Ionicons name="ban" size={16} color={theme.red} />
              <Text style={[styles.doNotTitle, { color: theme.text }]}>
                Do Not ({session.card.do_not.length})
              </Text>
            </View>
            <Ionicons
              name={showDoNot ? "chevron-up" : "chevron-down"}
              size={16}
              color={theme.text3}
            />
          </Pressable>
          {showDoNot && (
            <View
              style={[styles.doNotBody, { borderTopColor: theme.border }]}
            >
              {session.card.do_not.map((item, idx) => (
                <Text
                  key={idx}
                  style={[styles.doNotItem, { color: theme.text2 }]}
                >
                  • {item}
                </Text>
              ))}
            </View>
          )}
        </View>
      )}

      {/* Subtle Authoritative Sources Footer */}
      {session.card.sources.length > 0 && (
        <Text style={[styles.sources, { color: theme.text3 }]}>
          Source: {session.card.sources.map((s) => s.name).join(" · ")}
        </Text>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingHorizontal: 20,
    paddingTop: 4,
    paddingBottom: 32,
    gap: 14,
  },
  navRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  navBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 2,
  },
  navText: {
    fontSize: 15,
    fontWeight: "600",
  },
  stepPill: {
    fontSize: 13,
    fontWeight: "600",
  },
  switcherRow: {
    gap: 8,
    paddingVertical: 2,
  },
  switcherPill: {
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 999,
    borderWidth: 1,
    maxWidth: 220,
  },
  switcherText: {
    fontSize: 12,
    fontWeight: "600",
  },
  sosBanner: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    borderRadius: 16,
    paddingHorizontal: 16,
    paddingVertical: 13,
  },
  sosBannerLeft: {
    flexDirection: "row",
    alignItems: "center",
    gap: 9,
  },
  sosBannerText: {
    color: "#FFFFFF",
    fontSize: 15,
    fontWeight: "700",
  },
  cardMeta: {
    fontSize: 13,
    fontWeight: "500",
    paddingHorizontal: 2,
  },
  stepCard: {
    borderRadius: 24,
    borderWidth: 1,
    padding: 20,
    gap: 12,
  },
  terminalBadge: {
    alignSelf: "flex-start",
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 999,
  },
  terminalText: {
    fontSize: 12,
    fontWeight: "600",
  },
  headline: {
    fontSize: 25,
    fontWeight: "700",
    letterSpacing: -0.5,
    lineHeight: 30,
  },
  instruction: {
    fontSize: 16,
    lineHeight: 24,
  },
  warningBox: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    padding: 13,
    borderRadius: 14,
  },
  warningText: {
    flex: 1,
    fontSize: 14,
    lineHeight: 20,
    fontWeight: "500",
  },
  timerBox: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    padding: 14,
    borderRadius: 16,
    marginTop: 4,
  },
  timerLabel: {
    fontSize: 11,
    fontWeight: "600",
    textTransform: "uppercase",
    letterSpacing: 0.6,
  },
  timerValue: {
    fontSize: 28,
    fontWeight: "700",
    fontVariant: ["tabular-nums"],
  },
  timerActions: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  timerBtn: {
    paddingHorizontal: 18,
    paddingVertical: 10,
    borderRadius: 12,
  },
  timerBtnText: {
    color: "#FFFFFF",
    fontSize: 14,
    fontWeight: "700",
  },
  timerResetBtn: {
    width: 38,
    height: 38,
    borderRadius: 12,
    alignItems: "center",
    justifyContent: "center",
  },
  optionsStack: {
    gap: 10,
  },
  optionBtn: {
    minHeight: 54,
    borderRadius: 18,
    borderWidth: 1,
    paddingHorizontal: 18,
    paddingVertical: 14,
    alignItems: "center",
    justifyContent: "center",
  },
  optionText: {
    fontSize: 16,
    fontWeight: "600",
    textAlign: "center",
  },
  doNotCard: {
    borderRadius: 18,
    borderWidth: 1,
    overflow: "hidden",
  },
  doNotHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    paddingVertical: 14,
  },
  doNotHeaderLeft: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  doNotTitle: {
    fontSize: 14,
    fontWeight: "600",
  },
  doNotBody: {
    borderTopWidth: 1,
    paddingHorizontal: 16,
    paddingVertical: 12,
    gap: 8,
  },
  doNotItem: {
    fontSize: 13,
    lineHeight: 19,
  },
  sources: {
    fontSize: 11,
    textAlign: "center",
    paddingHorizontal: 8,
    paddingTop: 4,
  },
});
