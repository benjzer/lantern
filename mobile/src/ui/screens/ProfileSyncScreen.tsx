import React from "react";
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import type { LocalUserProfile } from "../../storage/localProfile";
import type { LanternTheme } from "../theme";

interface ProfileSyncScreenProps {
  theme: LanternTheme;
  profile: LocalUserProfile;
  cardCount: number;
  cardsVersion: number;
  pendingTelemetry: number;
  onUpdateProfile: (patch: Partial<LocalUserProfile>) => void;
}

const EMERGENCY_PRESETS = ["112", "911", "999"];

export function ProfileSyncScreen({
  theme,
  profile,
  cardCount,
  cardsVersion,
  pendingTelemetry,
  onUpdateProfile,
}: ProfileSyncScreenProps) {
  return (
    <ScrollView
      contentContainerStyle={styles.container}
      showsVerticalScrollIndicator={false}
    >
      <Text style={[styles.heading, { color: theme.text }]}>Profile</Text>

      {/* Emergency Number */}
      <View style={styles.section}>
        <Text style={[styles.sectionLabel, { color: theme.text3 }]}>
          LOCAL EMERGENCY NUMBER
        </Text>
        <View style={styles.presetRow}>
          {EMERGENCY_PRESETS.map((num) => {
            const active = profile.emergencyNumber === num;
            return (
              <Pressable
                key={num}
                onPress={() => onUpdateProfile({ emergencyNumber: num })}
                style={[
                  styles.presetBtn,
                  {
                    backgroundColor: active ? theme.red : theme.surface,
                    borderColor: active ? theme.red : theme.border,
                  },
                ]}
              >
                <Text
                  style={[
                    styles.presetText,
                    { color: active ? "#FFFFFF" : theme.text },
                  ]}
                >
                  {num}
                </Text>
              </Pressable>
            );
          })}
        </View>
      </View>

      {/* Medical ID (Apple Health Inset Grouped Style) */}
      <View style={styles.section}>
        <Text style={[styles.sectionLabel, { color: theme.text3 }]}>
          MEDICAL ID · STORED ON DEVICE
        </Text>
        <View
          style={[
            styles.groupCard,
            { backgroundColor: theme.surface, borderColor: theme.border },
          ]}
        >
          <View style={styles.fieldRow}>
            <Text style={[styles.fieldLabel, { color: theme.text2 }]}>
              Allergies
            </Text>
            <TextInput
              value={profile.allergies}
              onChangeText={(allergies) => onUpdateProfile({ allergies })}
              placeholder="e.g., Peanuts, Penicillin"
              placeholderTextColor={theme.text3}
              style={[styles.fieldInput, { color: theme.text }]}
            />
          </View>
          <View style={[styles.divider, { backgroundColor: theme.border }]} />
          <View style={styles.fieldRow}>
            <Text style={[styles.fieldLabel, { color: theme.text2 }]}>
              Medical notes
            </Text>
            <TextInput
              value={profile.medicalNotes}
              onChangeText={(medicalNotes) => onUpdateProfile({ medicalNotes })}
              placeholder="e.g., Asthma inhaler, Type-1 diabetes"
              placeholderTextColor={theme.text3}
              style={[styles.fieldInput, { color: theme.text }]}
            />
          </View>
          <View style={[styles.divider, { backgroundColor: theme.border }]} />
          <View style={styles.fieldRow}>
            <Text style={[styles.fieldLabel, { color: theme.text2 }]}>
              Emergency contact
            </Text>
            <TextInput
              value={profile.iceContactName}
              onChangeText={(iceContactName) =>
                onUpdateProfile({ iceContactName })
              }
              placeholder="Name"
              placeholderTextColor={theme.text3}
              style={[styles.fieldInput, { color: theme.text }]}
            />
          </View>
          <View style={[styles.divider, { backgroundColor: theme.border }]} />
          <View style={styles.fieldRow}>
            <Text style={[styles.fieldLabel, { color: theme.text2 }]}>
              Contact phone
            </Text>
            <TextInput
              value={profile.iceContactPhone}
              onChangeText={(iceContactPhone) =>
                onUpdateProfile({ iceContactPhone })
              }
              placeholder="+49 …"
              keyboardType="phone-pad"
              placeholderTextColor={theme.text3}
              style={[styles.fieldInput, { color: theme.text }]}
            />
          </View>
        </View>
      </View>

      {/* Offline Knowledge Pack Status */}
      <View style={styles.section}>
        <Text style={[styles.sectionLabel, { color: theme.text3 }]}>
          OFFLINE KNOWLEDGE PACK
        </Text>
        <View
          style={[
            styles.groupCard,
            { backgroundColor: theme.surface, borderColor: theme.border },
          ]}
        >
          <View style={styles.infoRow}>
            <Text style={[styles.infoLabel, { color: theme.text }]}>
              Saved emergency guides
            </Text>
            <Text style={[styles.infoValue, { color: theme.text2 }]}>
              {cardCount} guides · v{cardsVersion}
            </Text>
          </View>
          <View style={[styles.divider, { backgroundColor: theme.border }]} />
          <View style={styles.infoRow}>
            <Text style={[styles.infoLabel, { color: theme.text }]}>
              Offline logs queued
            </Text>
            <Text style={[styles.infoValue, { color: theme.text2 }]}>
              {pendingTelemetry}
            </Text>
          </View>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingHorizontal: 20,
    paddingTop: 12,
    paddingBottom: 36,
    gap: 22,
  },
  heading: {
    fontSize: 30,
    fontWeight: "700",
    letterSpacing: -0.6,
  },
  section: {
    gap: 8,
  },
  sectionLabel: {
    fontSize: 11,
    fontWeight: "600",
    letterSpacing: 0.8,
    paddingHorizontal: 6,
  },
  presetRow: {
    flexDirection: "row",
    gap: 10,
  },
  presetBtn: {
    flex: 1,
    paddingVertical: 13,
    borderRadius: 16,
    borderWidth: 1,
    alignItems: "center",
  },
  presetText: {
    fontSize: 16,
    fontWeight: "700",
  },
  groupCard: {
    borderRadius: 20,
    borderWidth: 1,
    overflow: "hidden",
  },
  fieldRow: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    gap: 4,
  },
  fieldLabel: {
    fontSize: 12,
    fontWeight: "500",
  },
  fieldInput: {
    fontSize: 15,
    padding: 0,
  },
  infoRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    paddingVertical: 14,
  },
  infoLabel: {
    fontSize: 15,
    fontWeight: "500",
  },
  infoValue: {
    fontSize: 14,
    fontWeight: "500",
  },
  divider: {
    height: StyleSheet.hairlineWidth,
    marginLeft: 16,
  },
});
