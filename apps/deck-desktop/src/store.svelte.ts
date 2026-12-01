// The state the windows share: what the backend sends, which requests the user
// opened in full and what they picked in a question. Each window has its own
// copy of this module.
import { listen } from "@tauri-apps/api/event";
import { invoke } from "@tauri-apps/api/core";
import { t } from "./i18n";
import type { Mode, Request, View } from "./deck";

export const deck = $state<{
  view: View | null;
  /// Requests whose full text the user opened: only those may be allowed.
  expanded: Record<string, boolean>;
  /// Per question request: for each question the picked options.
  picks: Record<string, number[][]>;
  /// Per question request: the question the card shows.
  steps: Record<string, number>;
  error: string | null;
  /// Counts up whenever answering buttons must wait again (`arm.ts`): the
  /// cards moved, something was answered, or the window came to the front.
  arm: number;
}>({ view: null, expanded: {}, picks: {}, steps: {}, error: null, arm: 0 });

/// Make every answering button wait again.
export function rearm() {
  deck.arm += 1;
}

/// The order of the open requests: a card that moves must not take a click
/// meant for the one that stood there.
let order = "";

/// Forget what belongs to requests that are gone.
function prune(v: View) {
  const open = new Set(v.agents.flatMap((a) => (a.request ? [a.request.id] : [])));
  for (const map of [deck.expanded, deck.picks, deck.steps]) {
    for (const id of Object.keys(map)) {
      if (!open.has(id)) delete map[id];
    }
  }
}

function take(v: View) {
  deck.view = v;
  prune(v);
  const now = v.agents.map((a) => a.request?.id ?? "").join("\n");
  if (now !== order) {
    order = now;
    rearm();
  }
}

/// Follow the backend; returns the function that stops it.
export function follow(): () => void {
  const stop = listen<View>("deck://state", (e) => take(e.payload));
  // "View" in a notification: the panel opens with the full text.
  const view = listen<string>("deck://view", (e) => {
    deck.expanded[e.payload] = true;
  });
  // What was sent before this page listened.
  invoke<View | null>("current").then((v) => {
    if (v && deck.view === null) take(v);
  });
  // A window that comes to the front (the panel after being hidden) shows
  // its buttons before they answer.
  window.addEventListener("focus", rearm);
  return () => {
    stop.then((f) => f());
    view.then((f) => f());
    window.removeEventListener("focus", rearm);
  };
}

async function send(command: string, args: Record<string, unknown> = {}) {
  rearm();
  try {
    await invoke(command, args);
    deck.error = null;
  } catch (e) {
    deck.error = t("Error: {error}", { error: String(e) });
  }
}

/// Open the full text of a shortened request. The cards below move.
export function expand(r: Request) {
  deck.expanded[r.id] = true;
  rearm();
}

/// Whether "allow" may be offered: a shortened request needs its full text first.
export function canAllow(r: Request): boolean {
  return r.questions.length === 0 && (!r.truncated || deck.expanded[r.id] === true);
}

/// Allow (with an index of `always_allow` for "always allow") or deny.
export function answer(r: Request, allow: boolean, always: number | null = null) {
  if (allow && !canAllow(r)) return;
  return send("answer", { requestId: r.id, allow, always });
}

// Questions, with the rules of the Mac app (`DeckModel`).

export function isPicked(r: Request, question: number, option: number): boolean {
  return deck.picks[r.id]?.[question]?.includes(option) ?? false;
}

/// Pick an option: one of a single choice, or on and off where several count.
export function pick(r: Request, question: number, option: number) {
  const q = r.questions[question];
  if (!q || option < 0 || option >= q.options.length) return;
  const p = deck.picks[r.id] ?? r.questions.map(() => []);
  if (p.length !== r.questions.length) return;
  const now = p[question];
  if (!q.multi_select) {
    p[question] = [option];
  } else if (now.includes(option)) {
    p[question] = now.filter((o) => o !== option);
  } else {
    p[question] = [...now, option];
  }
  deck.picks[r.id] = p;
}

export function step(r: Request): number {
  return Math.min(Math.max(deck.steps[r.id] ?? 0, 0), Math.max(r.questions.length - 1, 0));
}

/// The question on the card has a choice.
export function isStepPicked(r: Request): boolean {
  return (deck.picks[r.id]?.[step(r)]?.length ?? 0) > 0;
}

/// On to the next question, once this one has a choice.
export function nextQuestion(r: Request) {
  const i = step(r);
  if (isStepPicked(r) && i + 1 < r.questions.length) {
    deck.steps[r.id] = i + 1;
    rearm();
  }
}

/// Back to the question before: the choices stay.
export function previousQuestion(r: Request) {
  const i = step(r);
  if (i > 0) {
    deck.steps[r.id] = i - 1;
    rearm();
  }
}

/// Every question has a choice.
export function canAnswer(r: Request): boolean {
  const p = deck.picks[r.id];
  return (
    r.state === "held" &&
    r.questions.length > 0 &&
    p !== undefined &&
    p.length === r.questions.length &&
    p.every((x) => x.length > 0)
  );
}

/// Send the picked options, each question's indexes in order.
export function answerQuestion(r: Request) {
  const p = deck.picks[r.id];
  if (!canAnswer(r) || !p) return;
  return send("answer_question", {
    requestId: r.id,
    picks: p.map((x) => [...x].sort((a, b) => a - b)),
  });
}

export function setMode(mode: Mode) {
  return send("set_mode", { mode });
}

export function setWait(seconds: number) {
  return send("set_wait", { seconds });
}

export function openMain() {
  invoke("open_main").catch(() => {});
}

export function openSettings() {
  invoke("open_settings").catch(() => {});
}

export function quit() {
  invoke("quit").catch(() => {});
}
