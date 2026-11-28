import React, { useRef, useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import * as Haptics from "expo-haptics";
import type { EmergencyPlanCard } from "../../types/contracts";
import type { LanternTheme } from "../theme";

interface HelpHomeScreenProps {
  theme: LanternTheme;
  quickCards: EmergencyPlanCard[];
  totalCardCount: number;
  isRouting: boolean;
  onSubmitMessage: (text: string) => void;
  onSelectCard: (card: EmergencyPlanCard) => void;
  onBrowseAll: () => void;
}

export function HelpHomeScreen({
  theme,
  quickCards,
  totalCardCount,
  isRouting,
  onSubmitMessage,
  onSelectCard,
  onBrowseAll,
}: HelpHomeScreenProps) {
  const [text, setText] = useState("");
  const [voiceActive, setVoiceActive] = useState(false);
  const inputRef = useRef<TextInput>(null);

  const handleSend = () => {
    const trimmed = text.trim();
    if (!trimmed || isRouting) return;
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => {});
    onSubmitMessage(trimmed);
    setText("");
  };

  const handleVoiceTap = () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium).catch(() => {});
    setVoiceActive((prev) => !prev);
    // Focus keyboard input with Android's built-in offline voice dictation key ready
    setTimeout(() => inputRef.current?.focus(), 120);
  };

  return (
    <KeyboardAvoidingView
      style={styles.flex}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
    >
      <ScrollView
        contentContainerStyle={styles.container}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        {/* Minimal Apple Heading */}
        <View style={styles.headerBlock}>
          <Text style={[styles.heading, { color: theme.text }]}>
            How can I help?
          </Text>
        </View>

        {/* Center Hero: Clean Apple Voice Trigger */}
        <View style={styles.heroWrap}>
          <Pressable
            onPress={handleVoiceTap}
            style={({ pressed }) => [
              styles.micCircle,
              {
                backgroundColor: voiceActive ? theme.red : theme.blue,
                transform: [{ scale: pressed ? 0.96 : 1 }],
              },
            ]}
          >
            <Ionicons
              name={voiceActive ? "radio" : "mic"}
              size={40}
              color="#FFFFFF"
            />
          </Pressable>
          <Text style={[styles.micHint, { color: theme.text2 }]}>
            {voiceActive
              ? "Use your keyboard mic or type below"
              : "Tap to speak"}
          </Text>
        </View>

        {/* Bottom Section: Single-line Input Pill + DB-Driven Quick Situations */}
        <View style={styles.bottomStack}>
          <View
            style={[
              styles.inputBar,
              { backgroundColor: theme.surface, borderColor: theme.border },
            ]}
          >
            <TextInput
              ref={inputRef}
              value={text}
              onChangeText={setText}
              onSubmitEditing={handleSend}
              placeholder="Describe your situation…"
              placeholderTextColor={theme.text3}
              returnKeyType="send"
              style={[styles.input, { color: theme.text }]}
            />
            <Pressable
              onPress={handleSend}
              disabled={!text.trim() || isRouting}
              style={({ pressed }) => [
                styles.sendBtn,
                {
                  backgroundColor: text.trim() ? theme.blue : theme.surface2,
                  opacity: pressed ? 0.8 : 1,
                },
              ]}
            >
              <Ionicons
                name="arrow-up"
                size={18}
                color={text.trim() ? "#FFFFFF" : theme.text3}
              />
            </Pressable>
          </View>

          {/* Quick Situations dynamically populated from downloaded Knowledge Pack */}
          <View style={styles.quickSection}>
            <View style={styles.quickHeader}>
              <Text style={[styles.sectionLabel, { color: theme.text3 }]}>
                QUICK SITUATIONS
              </Text>
              <Pressable onPress={onBrowseAll} hitSlop={8}>
                <Text style={[styles.allLink, { color: theme.blue }]}>
                  All {totalCardCount}
                </Text>
              </Pressable>
            </View>

            <View style={styles.grid}>
              {quickCards.map((card) => (
                <Pressable
                  key={card.card_id}
                  onPress={() => {
                    Haptics.selectionAsync().catch(() => {});
                    onSelectCard(card);
                  }}
                  style={({ pressed }) => [
                    styles.quickCard,
                    {
                      backgroundColor: theme.surface,
                      borderColor: theme.border,
                      opacity: pressed ? 0.78 : 1,
                    },
                  ]}
                >
                  <Text
                    numberOfLines={2}
                    style={[styles.quickTitle, { color: theme.text }]}
                  >
                    {card.title}
                  </Text>
                  <Text
                    numberOfLines={1}
                    style={[styles.quickSub, { color: theme.text2 }]}
                  >
                    {card.summary}
                  </Text>
                </Pressable>
              ))}
            </View>
          </View>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  container: {
    flexGrow: 1,
    justifyContent: "space-between",
    paddingHorizontal: 20,
    paddingTop: 12,
    paddingBottom: 24,
  },
  headerBlock: {
    paddingTop: 4,
  },
  heading: {
    fontSize: 32,
    fontWeight: "700",
    letterSpacing: -0.7,
    lineHeight: 38,
  },
  heroWrap: {
    alignItems: "center",
    justifyContent: "center",
    paddingVertical: 32,
  },
  micCircle: {
    width: 112,
    height: 112,
    borderRadius: 56,
    alignItems: "center",
    justifyContent: "center",
    shadowColor: "#000",
    shadowOpacity: 0.25,
    shadowRadius: 16,
    shadowOffset: { width: 0, height: 8 },
    elevation: 8,
  },
  micHint: {
    fontSize: 14,
    fontWeight: "500",
    marginTop: 14,
  },
  bottomStack: {
    gap: 18,
  },
  inputBar: {
    flexDirection: "row",
    alignItems: "center",
    borderRadius: 999,
    borderWidth: 1,
    paddingLeft: 18,
    paddingRight: 6,
    paddingVertical: 6,
  },
  input: {
    flex: 1,
    fontSize: 15,
    paddingVertical: 8,
  },
  sendBtn: {
    width: 38,
    height: 38,
    borderRadius: 19,
    alignItems: "center",
    justifyContent: "center",
  },
  quickSection: {
    gap: 10,
  },
  quickHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 4,
  },
  sectionLabel: {
    fontSize: 11,
    fontWeight: "600",
    letterSpacing: 0.8,
  },
  allLink: {
    fontSize: 13,
    fontWeight: "600",
  },
  grid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
  },
  quickCard: {
    width: "48.3%",
    borderRadius: 18,
    borderWidth: 1,
    padding: 14,
    gap: 4,
  },
  quickTitle: {
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 19,
  },
  quickSub: {
    fontSize: 12,
  },
});
