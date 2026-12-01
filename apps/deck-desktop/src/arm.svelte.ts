// Buttons that answer react only a moment after they appear or change: a
// click meant for something else (a button that stood there, "View", the
// next question) must not answer.

/// How long they wait.
export const ARM_MS = 800;

/// Ready `ARM_MS` after `key` last changed. Call it while a component is set up.
export function armed(key: () => string): { readonly ready: boolean } {
  const s = $state<{ at: string | null }>({ at: null });
  $effect(() => {
    const k = key();
    s.at = null;
    const timer = setTimeout(() => (s.at = k), ARM_MS);
    return () => clearTimeout(timer);
  });
  return {
    get ready() {
      return s.at === key();
    },
  };
}
