# Lantern — Mobile Design Language & UI Agent Specification

> **Audience:** Frontend developers and AI coding/design agents extending `mobile/` (React Native / Expo) or `mobile/prototype/lantern-ui.html`.
> **Goal:** Preserve a unified, calm, Apple-inspired emergency interface across every new screen, modal, and component.

---

## 1. Design Philosophy

Lantern is opened by someone in a high-stress emergency — often in a dark room, outdoors in bright daylight, with shaky hands, low phone battery, and zero cell or internet connectivity.

Every layout and visual decision follows five strict principles:

1. **Calm Precision Over Alarm Chaos:** Inspired by Apple Health & iOS System UI. Clean typography, generous breathing room (`20px` horizontal margins, `14–22px` vertical rhythm), and hairline borders reduce cognitive load instead of flashing sirens.
2. **True OLED Black Default + Daylight Light Mode:** Dark mode (`#000000` background) conserves OLED battery during power outages and avoids blinding users at night. Light mode (`#F2F2F7` background, `#FFFFFF` cards) maintains outdoor legibility in direct sunlight. Both modes are first-class and switchable from the persistent header pill.
3. **Strict Semantic Color Discipline:** Monochrome neutral surfaces carry 90% of the interface. Saturated color is reserved strictly for meaning:
   - **Red** = Immediate danger, `112 / 911 / 999` emergency dial, destructive/urgent tree branch, "Do Not" warnings.
   - **Blue** = Primary interactive action (voice hero, send CTA, primary next step, active filter/tab, back navigation).
   - **Amber** = Lantern brand mark and non-fatal caution callouts (`node.warning`).
   - **Green** = Completed terminal state (`Action Complete · Keep Monitoring`).
4. **One Question / One Action at a Time:** During an active emergency (`DecisionTreeScreen`), show **one focused card** with large stacked thumb buttons (`minHeight: 54`). Never dump multi-paragraph medical walls of text or multi-column forms on the user.
5. **Zero Technical Friction:** No loading spinners blocking 112, no raw model JSON, no "LLM error" dialogs. Unknown or invalid routing silently transitions into `BrowseFallbackScreen` ("Pick what you need" + red `Emergency · Call 112`).

---

## 2. Color Token System (`mobile/src/ui/theme.ts`)

Always consume colors from `LanternTheme` via `getTheme(profile.theme)`. **Never hardcode hex values in screen or component styles** (exception: pure white `#FFFFFF` foreground text on solid `theme.blue` / `theme.red` buttons).

| Token | `DARK_THEME` (OLED Default) | `LIGHT_THEME` (Daylight) | Semantic Role |
|---|---|---|---|
| `bg` | `#000000` | `#F2F2F7` | Screen canvas (true OLED black / iOS grouped background) |
| `surface` | `#1C1C1E` | `#FFFFFF` | Primary elevated card, input pill, bottom sheet, grouped section |
| `surface2` | `#2C2C2E` | `#E5E5EA` | Secondary inset surface (timer box, disabled send button, cancel CTA, active light segment) |
| `surface3` | `#3A3A3C` | `#D1D1D6` | Tertiary control fill (timer reset button, active dark segment) |
| `border` | `rgba(255, 255, 255, 0.09)` | `rgba(0, 0, 0, 0.07)` | `1px` / hairline card borders and inset list dividers |
| `text` | `#F5F5F7` | `#1C1C1E` | Primary headlines, titles, input text |
| `text2` | `#98989F` | `#6E6E73` | Body instructions, subtitles, secondary metadata |
| `text3` | `#636366` | `#8E8E93` | Section headers (`UPPERCASE`), placeholders, inactive tab icons, source footer |
| `blue` | `#0A84FF` | `#007AFF` | Primary action fill, active tab, back chevron/text, active category/switcher pill |
| `red` | `#FF453A` | `#FF3B30` | Solid SOS banner, Dial CTA, `danger` decision option, active emergency number preset |
| `redSoft` | `rgba(255, 69, 58, 0.16)` | `rgba(255, 59, 48, 0.11)` | Tinted SOS header pill background & call-modal icon halo |
| `amber` | `#FF9F0A` | `#FF9500` | Lantern flame brand icon & warning callout icon |
| `amberSoft` | `rgba(255, 159, 10, 0.16)` | `rgba(255, 149, 0, 0.14)` | Caution callout (`node.warning`) surface fill |
| `green` | `#30D158` | `#34C759` | Terminal completion badge text & check icon |
| `greenSoft` | `rgba(48, 209, 88, 0.15)` | `rgba(52, 199, 89, 0.14)` | Terminal completion badge pill background |
| `tabBg` | `rgba(22, 22, 24, 0.94)` | `rgba(255, 255, 255, 0.95)` | Bottom 2-tab navigation bar surface |
| `overlay` | `rgba(0, 0, 0, 0.65)` | `rgba(0, 0, 0, 0.45)` | Modal backdrop behind `EmergencyCallModal` |

---

## 3. Typography Scale

Uses native platform system fonts (SF Pro on iOS, Roboto on Android; prototype uses `-apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", "Segoe UI", Roboto, sans-serif`).

| Role | Size | Weight | Letter Spacing | Line Height | Usage |
|---|---|---|---|---|---|
| Hero Heading | `32px` | `700` | `-0.7` | `38px` | `HelpHomeScreen` ("How can I help?") |
| Screen Title | `30px` / `26px` | `700` | `-0.6` / `-0.5` | — | `ProfileSyncScreen` (`30`), `BrowseFallbackScreen` (`26`) |
| Step Headline | `25px` | `700` | `-0.5` | `30px` | Active decision-tree step headline |
| Countdown Timer | `28px` | `700` | `tabular-nums` | — | `DecisionTreeScreen` timer readout (`fontVariant: ["tabular-nums"]`) |
| Modal Title | `20px` | `700` | `-0.3` | — | `EmergencyCallModal` title |
| Step Instruction / CTA | `16px` | `400` / `600`–`700` | `0` | `24px` | Decision step body (`400`), option/dial button labels (`600`–`700`) |
| Brand Wordmark | `16px` | `600` | `-0.3` | — | Header "Lantern" wordmark |
| Body / Input / Nav | `15px` | `400`–`600` | `0` | — | Text inputs, search bar, Back/Restart links, list card titles |
| Quick Card Title / Warning | `14px` | `500`–`600` | `0` | `19–20px` | 2×2 Quick Situation titles, warning callout, Do Not header |
| Pill / Meta / Subtext | `12–13px` | `500`–`700` | `0` | `17–19px` | SOS header pill (`13`/`700`), category pills (`13`/`600`), summaries (`12`) |
| Section Eyebrow / Tab / Sources | `11px` | `600` | `0.6–0.8` | — | Uppercase labels (`QUICK SITUATIONS`, `MEDICAL ID`, `TIMER`), tab labels, source footer |

---

## 4. Spacing, Shape & Touch Targets

### Spacing Rhythm
- **Screen horizontal gutter:** `20px` everywhere (`paddingHorizontal: 20`).
- **Vertical stack gaps:** `14px` on action/browse screens, `18–22px` between major sections, `10px` between stacked decision buttons or quick-grid cards.
- **Card internal padding:** `20px` (step card, modal sheet), `14–16px` (quick cards, list rows, inset profile rows).
- **Inset dividers:** `height: StyleSheet.hairlineWidth`, `marginLeft: 16`, color `theme.border` (Apple Health grouped-table style).

### Corner Radius Scale
| Radius | Applied To |
|---|---|
| `999` (full pill) | Theme segmented toggle, header `112` pill, text input bar, category/multi-card switcher pills, terminal badge |
| `56` (circle `112×112`) | Hero voice trigger button |
| `28` | Bottom-sheet confirmation modal (`EmergencyCallModal`) |
| `24` | Focused decision-tree step card (`DecisionTreeScreen`) |
| `20` | Inset-grouped settings cards (`ProfileSyncScreen`) |
| `18` | Quick-situation cards, catalog list cards, decision option buttons, `Do Not` accordion, bottom SOS CTA |
| `16` | SOS banner, modal action buttons, timer box, emergency number preset buttons |
| `14` | Search bar, amber warning callout box |
| `12` | Compact timer `Start`/`Pause` and reset buttons |

### Accessibility & Panic-Ergonomic Targets
- **Hero mic button:** `112×112` centered with soft drop shadow (`elevation: 8`) and press scale (`0.96`).
- **Decision option buttons:** `minHeight: 54`, full width, centered text, `10px` gap so wet or trembling thumbs never mis-tap adjacent branches.
- **Hit slop:** Compact text/icon controls (`All 50`, `Back`, `Restart`, clear search `×`) always include `hitSlop={8}` or `hitSlop={10}`.

---

## 5. Information Architecture & Component Inventory

```text
App.tsx (SafeAreaProvider -> SafeAreaView + StatusBar)
├── Header.tsx                     # Persistent: [Moon|Sun pill]  [🔥 Lantern]  [📞 112]
├── Main Content Slot (tab === "help" | "profile")
│   ├── HelpHomeScreen.tsx         # helpView === "home": Heading + Hero Mic + Input Pill + 2x2 Quick Situations
│   ├── DecisionTreeScreen.tsx     # helpView === "tree": Nav Row + Multi-Card Pills + SOS Banner + Step Card + Options + Do Not + Sources
│   ├── BrowseFallbackScreen.tsx   # helpView === "browse": Back + Search + Category Pills + Card List + Red Call 112 CTA
│   └── ProfileSyncScreen.tsx      # tab === "profile": 112/911/999 Presets + Local Medical ID + Offline Knowledge Pack
├── Minimal 2-Tab Bottom Bar       # [Help (shield)] | [Profile (person)]
└── EmergencyCallModal.tsx         # Global bottom-sheet confirmation -> Linking.openURL("tel:" + emergencyNumber)
```

### Interaction & Haptics Map (`expo-haptics`)
- Send message / choose decision option: `Haptics.impactAsync(Light)`
- Tap hero mic button: `Haptics.impactAsync(Medium)`
- Tap quick situation / step back: `Haptics.selectionAsync()`
- Countdown timer completes (`0:00`): `Haptics.notificationAsync(Success)`
- Always catch `.catch(() => {})` on Haptics calls so simulators/web previews never throw.

### Hardware Back Handling (Android)
Implemented in `mobile/App.tsx`:
1. If `EmergencyCallModal` is open → close modal.
2. Else if on `Profile` tab → switch to `Help` tab.
3. Else if on `tree` or `browse` view → return to `home`.
4. Else allow system back.

### Icons
- Native app uses `@expo/vector-icons` (`Ionicons`) exclusively: `moon`, `sunny`, `flame`, `call`, `mic`, `radio`, `arrow-up`, `chevron-back`, `chevron-forward`, `chevron-up`, `chevron-down`, `checkmark-circle`, `warning`, `refresh`, `ban`, `search`, `close-circle`, `shield`/`shield-outline`, `person`/`person-outline`.

---

## 6. Agent Guardrails (DO / DO NOT)

### DO
- Use `LanternTheme` tokens from `mobile/src/ui/theme.ts` for every background, border, icon, and text color.
- Test and verify visual legibility in **both** `DARK_THEME` and `LIGHT_THEME`.
- Keep all emergency copy driven by `EmergencyPlanCard` objects from `OfflineCardStore` (matching `contracts/card.schema.json`).
- Keep `DecisionTreeScreen` driven by the immutable state machine in `mobile/src/engine/decisionTree.ts`.
- Keep `Header` (`112` pill) and `EmergencyCallModal` reachable in 1–2 taps from any new view.
- Support `node.timer_seconds`, `node.warning`, `node.call_emergency_prompt`, `card.do_not`, and `opt.style` (`primary` | `danger` | `secondary`) without altering contract field names.

### DO NOT
- **Never** render raw unvalidated LLM output or free-form AI medical prose on screen.
- **Never** add a 3rd or 4th bottom tab or heavy nested drawers that slow down panicked navigation.
- **Never** add external CDN fonts, remote images, or network-dependent assets to `mobile/src/`.
- **Never** display scary technical errors (`JSON.parse failed`, `Model unavailable`) — route cleanly into `BrowseFallbackScreen`.
- **Never** edit `mobile/src/data/seedCards.json` by hand — edit `data/seed-cards/*.json`, run `python3 data/scripts/validate_cards.py`, then run `node mobile/scripts/bundle-cards.mjs`.

---

## 7. Copy-Paste System Prompts for Other Agents

### A. System Prompt for UI / Frontend Agents Working on Lantern
Give this prompt to any AI coding or design agent asked to add or refine screens in `mobile/`:

```text
You are building UI for Lantern, an offline-first React Native (Expo + TypeScript) emergency first-response mobile app.
Follow mobile/DESIGN_LANGUAGE.md and mobile/src/ui/theme.ts strictly:
- Visual language: Apple-clean, calm, zero-clutter panic-friendly UI supporting OLED Dark (#000000 bg, #1C1C1E surface) and Daylight Light (#F2F2F7 bg, #FFFFFF surface). Never hardcode theme colors; always use LanternTheme tokens.
- Semantic color restraint: Red (#FF453A/#FF3B30) only for SOS/danger/112/Do Not; Blue (#0A84FF/#007AFF) for primary actions & active navigation; Amber (#FF9F0A/#FF9500) for brand flame & cautions; Green (#30D158/#34C759) for terminal completion.
- Ergonomics: 20px screen horizontal padding, 54px+ min-height action buttons, Ionicons only, expo-haptics (with .catch(() => {})), tabular-nums for timers, and 2-tab navigation (Help | Profile).
- Safety & Offline: Zero runtime network calls or remote CDNs. Never render free-form LLM medical text; render only validated EmergencyPlanCard decision trees from OfflineCardStore. Route unrecognized queries silently into BrowseFallbackScreen with an obvious Call 112 action.
```

### B. Canonical On-Device Router System Prompt (LLM Runtime)
The on-device `SmolLM2-135M-Instruct` + LoRA model uses the exact prompt exported by:
- TypeScript: `LANTERN_ROUTER_SYSTEM_PROMPT` in [`mobile/src/engine/systemPrompt.ts`](src/engine/systemPrompt.ts)
- Python / Distil Labs: `ml/scripts/build_prompt.py` and `ml/distil/job_description.json`

Always pass `temperature: 0` and validate raw output through `parseAndValidateModelOutput(raw, store)` in `mobile/src/engine/appLogic.ts`.
