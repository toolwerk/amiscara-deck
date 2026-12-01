<script lang="ts">
  // The settings window, as on the Mac (`Views/DeckSettingsView.swift`), with
  // what the desktop app has: text size, approvals and Claude Code.
  import { onMount } from "svelte";
  import { invoke } from "@tauri-apps/api/core";
  import { t } from "./i18n";
  import ModeSwitch from "./ModeSwitch.svelte";
  import { wait, waitLabel } from "./deck";
  import { deck, follow, setWait } from "./store.svelte";
  import { fitWindow } from "./fit.svelte";
  import { choose, sizeTitle, sizes, textSize } from "./textSize.svelte";

  const WIDTH = 480;
  const MAX_HEIGHT = 760;

  onMount(follow);

  /// Whether Claude Code reports to Deck: "installed", "missing" or "unknown".
  let hooks = $state("unknown");
  let installing = $state(false);
  let hooksError = $state<string | null>(null);
  function refreshHooks() {
    invoke<string>("hooks_state").then((s) => (hooks = s));
  }
  onMount(refreshHooks);

  async function installHooks() {
    installing = true;
    try {
      await invoke("install_hooks");
      hooksError = null;
      refreshHooks();
    } catch (e) {
      hooksError = String(e);
    } finally {
      installing = false;
    }
  }

  const settings = $derived(deck.view?.connected ? (deck.view.settings ?? null) : null);
  /// The slider moves at once; the daemon hears the value when it is let go.
  let dragged = $state<number | null>(null);
  const seconds = $derived(dragged ?? settings?.wait_secs ?? 120);
  // The slider keeps its place until the daemon reports the new value, at
  // most a few seconds (an answer lost on the way, or another program set
  // another value), and never without a connection.
  $effect(() => {
    if (dragged !== null && (settings === null || settings.wait_secs === dragged)) dragged = null;
  });
  let letGo: ReturnType<typeof setTimeout> | undefined;
  async function release(value: number) {
    clearTimeout(letGo);
    await setWait(value);
    if (deck.error) dragged = null;
    letGo = setTimeout(() => (dragged = null), 3000);
  }

  let page: HTMLElement | undefined = $state();
  $effect(() => {
    if (page) return fitWindow(page, WIDTH, MAX_HEIGHT);
  });

  function hooksText(state: string): string {
    switch (state) {
      case "installed":
        return t("Installed.");
      case "missing":
        return t("Not installed. Agents appear only after installing.");
      default:
        return t("Status unknown.");
    }
  }
</script>

<svelte:window onfocus={refreshHooks} />

<main bind:this={page}>
  <section>
    <h2>{t("Appearance")}</h2>
    <div class="group">
      <div class="row">
        <span>{t("Text size")}</span>
        <div class="segments" role="radiogroup" aria-label={t("Text size")}>
          {#each sizes as s}
            {@const on = textSize.current === s}
            <button class:on role="radio" aria-checked={on} onclick={() => choose(s)}>{sizeTitle(s)}</button>
          {/each}
        </div>
      </div>
      <div class="small">{t("In the window also with Ctrl+, Ctrl- and Ctrl0.")}</div>
    </div>
  </section>

  <section>
    <h2>{t("Approvals")}</h2>
    <div class="group">
      <ModeSwitch />
      <div class="wait">
        <div class="line">
          <span>{t("Wait time for a request")}</span>
          <span class="value">{waitLabel(seconds)}</span>
        </div>
        <input
          type="range"
          min={wait.min}
          max={wait.max}
          step={wait.step}
          value={seconds}
          disabled={settings === null}
          aria-label={t("Wait time")}
          aria-valuetext={waitLabel(seconds)}
          oninput={(e) => {
            clearTimeout(letGo);
            dragged = Number(e.currentTarget.value);
          }}
          onchange={(e) => release(Number(e.currentTarget.value))}
        />
        <div class="line small">
          <span>{waitLabel(wait.min)}</span>
          <span>{waitLabel(wait.max)}</span>
        </div>
        <div class="note-left">{t("After that the request stays in the terminal.")}</div>
      </div>
    </div>
  </section>

  <section>
    <h2>Claude Code</h2>
    <div class="group">
      <div>{hooksText(hooks)}</div>
      {#if hooks === "missing"}
        <button class="primary" disabled={installing} onclick={installHooks}>{t("Connect Claude Code")}</button>
      {/if}
      {#if hooksError}
        <div class="small error">{hooksError}</div>
      {/if}
    </div>
  </section>
  {#if deck.error}
    <p class="small error">{deck.error}</p>
  {/if}
</main>

<style>
  main {
    display: flex;
    flex-direction: column;
    gap: var(--space-6);
    padding: var(--space-6) var(--space-6) 20px;
  }
  h2 {
    margin: 0 0 var(--space-2) var(--space-1);
    font-size: var(--fs-13);
    font-weight: 600;
    color: var(--text);
  }
  .group {
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
    padding: var(--space-5);
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: var(--radius-card);
  }
  .row {
    display: flex;
    align-items: center;
    gap: var(--space-5);
  }
  .segments {
    flex: 1;
    display: flex;
    gap: 2px;
    padding: 2px;
    background: var(--inset);
    border: 1px solid var(--line);
    border-radius: var(--radius-box);
  }
  .segments button {
    flex: 1;
    padding: var(--space-1) var(--space-2);
    border: none;
    border-radius: 6px;
    background: none;
    font-size: var(--fs-12);
    color: var(--secondary);
    white-space: nowrap;
  }
  .segments button.on {
    background: var(--card);
    color: var(--text);
    font-weight: 600;
    box-shadow: 0 0 0 1px var(--line);
  }
  .small {
    font-size: var(--fs-11);
    color: var(--secondary);
  }
  .wait {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }
  .line {
    display: flex;
    justify-content: space-between;
    gap: var(--space-3);
  }
  .wait > .line:first-child {
    font-size: var(--fs-14);
  }
  .value {
    font-variant-numeric: tabular-nums;
  }
  input[type="range"] {
    width: 100%;
    accent-color: var(--teal);
  }
  .note-left {
    font-size: var(--fs-12);
    color: var(--secondary);
  }
  .error {
    color: var(--error);
  }
  .group button.primary {
    align-self: flex-start;
  }
</style>
