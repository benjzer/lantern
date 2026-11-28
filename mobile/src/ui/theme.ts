/**
 * Apple-inspired OLED Dark & Daylight Light design tokens for Lantern.
 */

import type { ThemePreference } from "../storage/localProfile";

export interface LanternTheme {
  mode: ThemePreference;
  bg: string;
  surface: string;
  surface2: string;
  surface3: string;
  border: string;
  text: string;
  text2: string;
  text3: string;
  blue: string;
  red: string;
  redSoft: string;
  amber: string;
  amberSoft: string;
  green: string;
  greenSoft: string;
  tabBg: string;
  overlay: string;
}

export const DARK_THEME: LanternTheme = {
  mode: "dark",
  bg: "#000000",
  surface: "#1C1C1E",
  surface2: "#2C2C2E",
  surface3: "#3A3A3C",
  border: "rgba(255, 255, 255, 0.09)",
  text: "#F5F5F7",
  text2: "#98989F",
  text3: "#636366",
  blue: "#0A84FF",
  red: "#FF453A",
  redSoft: "rgba(255, 69, 58, 0.16)",
  amber: "#FF9F0A",
  amberSoft: "rgba(255, 159, 10, 0.16)",
  green: "#30D158",
  greenSoft: "rgba(48, 209, 88, 0.15)",
  tabBg: "rgba(22, 22, 24, 0.94)",
  overlay: "rgba(0, 0, 0, 0.65)",
};

export const LIGHT_THEME: LanternTheme = {
  mode: "light",
  bg: "#F2F2F7",
  surface: "#FFFFFF",
  surface2: "#E5E5EA",
  surface3: "#D1D1D6",
  border: "rgba(0, 0, 0, 0.07)",
  text: "#1C1C1E",
  text2: "#6E6E73",
  text3: "#8E8E93",
  blue: "#007AFF",
  red: "#FF3B30",
  redSoft: "rgba(255, 59, 48, 0.11)",
  amber: "#FF9500",
  amberSoft: "rgba(255, 149, 0, 0.14)",
  green: "#34C759",
  greenSoft: "rgba(52, 199, 89, 0.14)",
  tabBg: "rgba(255, 255, 255, 0.95)",
  overlay: "rgba(0, 0, 0, 0.45)",
};

export function getTheme(mode: ThemePreference): LanternTheme {
  return mode === "light" ? LIGHT_THEME : DARK_THEME;
}
