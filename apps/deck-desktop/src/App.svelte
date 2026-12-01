<script lang="ts">
  // The panel at the symbol in the tray, as on the Mac (`Views/PanelView.swift`):
  // header with the waiting ones, the switch for approvals, a card per agent,
  // today's cost and a footer. The window takes the size of its content.
  import { onMount } from "svelte";
  import { invoke } from "@tauri-apps/api/core";
  import { plural, t } from "./i18n";
  import AgentCard from "./AgentCard.svelte";
  import ModeSwitch from "./ModeSwitch.svelte";
  import { costAmount } from "./deck";
  import { deck, follow, openMain, openSettings, quit } from "./store.svelte";
  import { fitWindow } from "./fit.svelte";

  /// The width at the normal text size; it grows with the text.
  const WIDTH = 380;
  /// The panel grows with its content up to here, then the list scrolls.
  const MAX_HEIGHT = 760;

  let now = $state(Date.now());
  onMount(() => {
    const stop = follow();
    const clock = setInterval(() => (now = Date.now()), 10_000);
    return () => {
      stop();
      clearInterval(clock);
    };
  });

  /// Whether Claude Code reports to Deck: "installed", "missing" or "unknown".
  let hooks = $state("unknown");
  let installing = $state(false);
  let hooksError = $state<string | null>(null);
  function refreshHooks() {
    invoke<string>("hooks_state").then((s) => (hooks = s));
  }
  // Again on every opening: the settings may have connected it meanwhile.
  onMount(refreshHooks);

  async function installHooks() {
    installing = true;
    try {
      await invoke("install_hooks");
      hooksError = null;
      hooks = await invoke<string>("hooks_state");
    } catch (e) {
      hooksError = String(e);
    } finally {
      installing = false;
    }
  }

  // The window follows the content and the text size.
  let panel: HTMLElement | undefined = $state();
  $effect(() => {
    if (panel) return fitWindow(panel, WIDTH, MAX_HEIGHT);
  });

  function onKey(e: KeyboardEvent) {
    if (e.key === "Escape") invoke("hide_panel").catch(() => {});
  }

  const agents = $derived(deck.view?.agents ?? []);
  const waiting = $derived(agents.filter((a) => a.status === "blocked").length);
  const today = $derived(deck.view?.today_micro_usd ?? null);
</script>

<svelte:window onkeydown={onKey} onfocus={refreshHooks} />

<main bind:this={panel}>
  <header>
    <strong>Amiscara Deck</strong>
    <span class="spacer"></span>
    {#if waiting > 0}
      <span class="pill">{t("{n} waiting", { n: waiting })}</span>
    {/if}
    {#if deck.view?.connected}
      <span class="count">{plural("{n} agent", "{n} agents", agents.length)}</span>
    {/if}
  </header>
  <hr />
  <div class="mode"><ModeSwitch /></div>

  {#if hooks === "missing"}
    <div class="setup">
      <p>{t("Claude Code does not report to Deck yet.")}</p>
      <button class="primary" disabled={installing} onclick={installHooks}>{t("Connect Claude Code")}</button>
      {#if hooksError}
        <p class="warn">{hooksError}</p>
      {/if}
    </div>
  {/if}

  {#if deck.view === null}
    <p class="note pad">{t("Connecting to the daemon …")}</p>
  {:else if !deck.view.connected}
    <p class="note pad">{deck.view.problem}</p>
  {:else if agents.length === 0}
    <p class="note pad">{t("No agent yet. Start Claude Code in a terminal.")}</p>
  {:else}
    <div class="list">
      {#each agents as a (a.id)}
        <AgentCard agent={a} {now} />
      {/each}
    </div>
  {/if}
  {#if deck.error}
    <p class="error">{deck.error}</p>
  {/if}

  {#if today !== null && today > 0}
    <hr />
    <div class="cost" title={t("Estimate of Claude Code, not a billed amount.")}>
      {t("Today ≈ {amount}", { amount: costAmount(today) })}
    </div>
  {/if}
  <hr />
  <footer>
    <button class="plain secondary-text" onclick={openSettings}>{t("Settings")}</button>
    <span class="spacer"></span>
    <button class="plain" onclick={openMain}>{t("Open window")}</button>
    <button class="plain secondary-text" onclick={quit}>{t("Quit")}</button>
  </footer>
</main>

<style>
  /* Never higher than the window may get (fitWindow sets the limit from the
     screen, never from the window): the list scrolls inside, header and
     footer stay. */
  main {
    display: flex;
    flex-direction: column;
    max-height: 760px;
  }
  header {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    padding: 14px var(--space-6);
  }
  header strong {
    font-size: var(--fs-15);
    font-weight: 600;
  }
  .spacer {
    flex: 1;
  }
  .pill {
    padding: 3px 9px;
    border-radius: 999px;
    background: var(--amber);
    color: var(--on-amber);
    font-size: var(--fs-12);
    font-weight: 600;
  }
  .count {
    font-size: var(--fs-12);
    color: var(--secondary);
  }
  hr {
    flex: none;
    width: 100%;
    margin: 0;
    border: none;
    border-top: 1px solid var(--line);
  }
  .mode {
    padding: var(--space-4) var(--space-5) 0;
  }
  .setup {
    margin: var(--space-3) var(--space-5) 0;
    padding: var(--space-5);
    background: var(--card);
    border: 1px solid var(--teal);
    border-radius: var(--radius-card);
  }
  .setup p {
    margin: 0 0 var(--space-3);
  }
  .setup button {
    width: 100%;
  }
  hr,
  header,
  footer,
  .mode,
  .setup,
  .cost {
    flex-shrink: 0;
  }
  .pad {
    margin: 0;
    padding: 28px;
  }
  /* Takes what the window leaves; beyond that it scrolls. */
  .list {
    flex: 0 1 auto;
    min-height: calc(76px * var(--scale));
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
    padding: var(--space-5);
  }
  .error {
    margin: 0;
    padding: 0 var(--space-6) var(--space-3);
    font-size: var(--fs-12);
    color: var(--error);
  }
  .cost {
    padding: var(--space-3) var(--space-6);
    font-size: var(--fs-12);
    color: var(--secondary);
  }
  footer {
    flex: none;
    display: flex;
    align-items: center;
    gap: var(--space-5);
    height: var(--button-height);
    padding: 0 var(--space-6);
  }
  footer button {
    font-size: var(--fs-13);
  }
  .secondary-text {
    color: var(--secondary);
  }
</style>
