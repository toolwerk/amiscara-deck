<script lang="ts">
  // The request of a waiting agent inside its card, as on the Mac
  // (`Views/RequestCardView.swift`). Held: Allow and Deny, a shortened one
  // with View first; a question with its choices; waiting in the terminal.
  import { t } from "./i18n";
  import QuestionAnswer from "./QuestionAnswer.svelte";
  import {
    type Request,
    alwaysAllowTarget,
    answerable,
    askable,
    fullText,
    isBroad,
    isInteractive,
    isLong,
    requestTitle,
    terminalHint,
  } from "./deck";
  import { answer, canAllow, deck } from "./store.svelte";
  import { ARM_MS } from "./arm";

  let { request: r }: { request: Request } = $props();

  const expanded = $derived(deck.expanded[r.id] === true);
  const full = $derived(fullText(r));
  const allowed = $derived(canAllow(r));

  /// Buttons that answer wait a moment after a request appears, opens in
  /// full, moves, after any answer and when the window comes to the front: a
  /// click meant for something else must not answer this one.
  let armed = $state<string | null>(null);
  const key = $derived(`${r.id}:${expanded ? 1 : 0}:${deck.arm}`);
  $effect(() => {
    const k = key;
    armed = null;
    const timer = setTimeout(() => (armed = k), ARM_MS);
    return () => clearTimeout(timer);
  });
  const ready = $derived(armed === key);
</script>

{#if answerable(r)}
  <div class="held">
    <div class="box">
      <div class="intro">{expanded && r.truncated ? t("Full text") : requestTitle(r.tool_name)}</div>
      {#if expanded && r.truncated}
        <pre class:long={isLong(full)}>{full}</pre>
      {:else}
        <pre>{r.summary}</pre>
      {/if}
      {#if r.truncated && !expanded}
        <div class="small warn">{t("Shortened. Allow works only after you have seen everything.")}</div>
      {:else if r.truncated}
        <div class="small">{t("Hidden characters appear as ⟦U+202E⟧. A typed ⟦ appears twice.")}</div>
      {/if}
    </div>
    <div class="buttons">
      {#if allowed}
        <button class="primary" disabled={!ready} onclick={() => answer(r, true)}>{t("Allow")}</button>
      {:else}
        <button class="secondary" onclick={() => (deck.expanded[r.id] = true)}>{t("View")}</button>
      {/if}
      <button class="secondary" disabled={!ready} onclick={() => answer(r, false)}>{t("Deny")}</button>
    </div>
    {#if allowed}
      {#each r.always_allow as option (option.index)}
        <button class="always" disabled={!ready} onclick={() => answer(r, true, option.index)}>
          <span class="rule">{t("Always allow: ")}<code>{option.rules.join(", ")}</code></span>
          <span class="target" class:broad={isBroad(option.destination)}>
            {alwaysAllowTarget(option.destination)}
          </span>
        </button>
      {/each}
    {/if}
  </div>
{:else if askable(r)}
  <QuestionAnswer request={r} />
{:else if r.state === "answered"}
  <div class="answered">{t("Answered")}</div>
{:else}
  <div class="terminal">
    {#if isInteractive(r.tool_name)}
      <div class="intro strong">{requestTitle(r.tool_name)}</div>
      <pre class:long={isLong(full)} class:fixed={isLong(full)}>{full}</pre>
    {:else}
      <pre>{r.summary}</pre>
    {/if}
    <div class="hint">{terminalHint(r.tool_name)}</div>
  </div>
{/if}

<style>
  .held {
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }
  .box {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    padding: var(--space-4);
    background: var(--inset);
    border-radius: var(--radius-box);
  }
  .intro {
    font-size: var(--fs-12);
    color: var(--secondary);
  }
  .intro.strong {
    font-weight: 600;
    color: var(--waiting);
  }
  pre {
    margin: 0;
    white-space: pre-wrap;
    word-break: break-word;
    font: var(--fs-12) / 1.4 ui-monospace, "DejaVu Sans Mono", Consolas, monospace;
    color: var(--text);
    user-select: text;
  }
  /* Long: scrolls inside its box. */
  pre.long {
    max-height: calc(180px * var(--scale));
    overflow: auto;
  }
  pre.fixed {
    height: calc(180px * var(--scale));
  }
  .small {
    font-size: var(--fs-11);
    color: var(--secondary);
  }
  .small.warn {
    color: var(--waiting);
  }
  .buttons {
    display: flex;
    gap: var(--space-3);
  }
  .buttons button {
    flex: 1;
  }
  .always {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    justify-content: center;
    gap: 2px;
    min-height: 44px;
    padding: var(--space-1) 0 0;
    border: none;
    border-top: 1px solid var(--line);
    border-radius: 0;
    background: none;
    text-align: left;
  }
  .rule {
    font-size: var(--fs-12);
    color: var(--tertiary);
  }
  .rule code {
    font: var(--fs-12) ui-monospace, "DejaVu Sans Mono", Consolas, monospace;
  }
  .target {
    font-size: var(--fs-11);
    color: var(--secondary);
  }
  .target.broad {
    color: var(--waiting);
  }
  .terminal {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }
  .hint,
  .answered {
    font-size: var(--fs-12);
    color: var(--secondary);
  }
</style>
