// Whether Claude Code reports to Deck, and connecting it: the panel and the
// settings show the same. Each window has its own copy of this module.
import { invoke } from "@tauri-apps/api/core";

export const hooks = $state<{
  /// "installed", "missing" or "unknown".
  state: string;
  installing: boolean;
  error: string | null;
}>({ state: "unknown", installing: false, error: null });

export async function refreshHooks() {
  try {
    hooks.state = await invoke<string>("hooks_state");
  } catch {
    hooks.state = "unknown";
  }
}

/// Install the hooks in Claude Code, on a click.
export async function installHooks() {
  hooks.installing = true;
  try {
    await invoke("install_hooks");
    hooks.error = null;
    await refreshHooks();
  } catch (e) {
    hooks.error = String(e);
  } finally {
    hooks.installing = false;
  }
}
