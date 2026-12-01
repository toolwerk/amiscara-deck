// How large the texts are, in four steps as on the Mac (`Model/TextSize.swift`).
// It lives on this machine only: saved in the webview, which all windows share,
// and passed to the open windows with the event `deck://text-size`.
import { emit, listen } from "@tauri-apps/api/event";
import { t } from "./i18n";

export type TextSize = "small" | "normal" | "large" | "extraLarge";

export const sizes: TextSize[] = ["small", "normal", "large", "extraLarge"];

/// The share of the normal size, as `TextSize.scale` (scripts/theme.py compares them).
export const scales: Record<TextSize, number> = {
  small: 0.9,
  normal: 1.0,
  large: 1.15,
  extraLarge: 1.3,
};

const KEY = "deck.textSize";
const EVENT = "deck://text-size";

export const textSize = $state<{ current: TextSize }>({ current: "normal" });

function isSize(value: unknown): value is TextSize {
  return typeof value === "string" && (sizes as string[]).includes(value);
}

/// One step up; the largest stays.
export function larger(s: TextSize): TextSize {
  return sizes[Math.min(sizes.indexOf(s) + 1, sizes.length - 1)];
}

/// One step down; the smallest stays.
export function smaller(s: TextSize): TextSize {
  return sizes[Math.max(sizes.indexOf(s) - 1, 0)];
}

export function sizeTitle(s: TextSize): string {
  switch (s) {
    case "small":
      return t("Small");
    case "normal":
      return t("Normal");
    case "large":
      return t("Large");
    case "extraLarge":
      return t("Extra large");
  }
}

export function scale(): number {
  return scales[textSize.current];
}

function apply(s: TextSize) {
  textSize.current = s;
  document.documentElement.style.setProperty("--scale", String(scales[s]));
}

/// What was saved; nothing or something unknown is "Normal". Before the page
/// is drawn, so it never shows in the wrong size.
export function load() {
  let saved: string | null = null;
  try {
    saved = localStorage.getItem(KEY);
  } catch {
    saved = null;
  }
  apply(isSize(saved) ? saved : "normal");
}

/// Take a size, keep it and tell the other windows.
export function choose(s: TextSize) {
  try {
    localStorage.setItem(KEY, s);
  } catch {
    // Not kept: it still holds until the program ends.
  }
  apply(s);
  emit(EVENT, s).catch(() => {});
}

/// Follow a size chosen in another window.
export function followTextSize() {
  listen<string>(EVENT, (e) => {
    if (isSize(e.payload)) apply(e.payload);
  }).catch(() => {});
}
