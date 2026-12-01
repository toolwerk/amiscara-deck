// Texts of the panel: English in the code, other languages from po/de.po,
// which the backend hands over once (`catalog`). `scripts/i18n.py extract`
// finds every t("...") and plural("...", "...") here as it
// does in Rust.
import { invoke } from "@tauri-apps/api/core";

let texts: Record<string, string> = {};

export async function loadTexts(): Promise<void> {
  try {
    texts = await invoke<Record<string, string>>("catalog", { locale: navigator.language });
  } catch {
    texts = {};
  }
}

type Args = Record<string, string | number>;

function fill(text: string, args: Args): string {
  return text.replace(/\{([A-Za-z_][A-Za-z0-9_]*)\}/g, (all, name: string) =>
    name in args ? String(args[name]) : all,
  );
}

/// The text in the language of the system, with {placeholders} filled.
export function t(msgid: string, args: Args = {}): string {
  return fill(texts[msgid] ?? msgid, args);
}

/// The singular for `n` 1, else the plural; `{n}` is the number. The catalog
/// holds the plural of a translation under `other:<singular>`.
export function plural(one: string, other: string, n: number, args: Args = {}): string {
  const text = n === 1 ? (texts[one] ?? one) : (texts[`other:${one}`] ?? other);
  return fill(text, { n, ...args });
}
