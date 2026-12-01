<script lang="ts">
  // The main window, as on the Mac (`Views/MainWindowView.swift`): whole agent
  // cards in a grid with a status filter, and a column with the details of
  // the selected one (request, last task, key figures, history).
  import { onMount } from "svelte";
  import { t } from "./i18n";
  import AgentCard from "./AgentCard.svelte";
  import ContextBar from "./ContextBar.svelte";
  import RequestCard from "./RequestCard.svelte";
  import StatusDot from "./StatusDot.svelte";
  import {
    type Filter,
    contextFill,
    contextText,
    costAmount,
    displayName,
    filterTitle,
    filters,
    historyText,
    matches,
    relativeShort,
    statusColor,
    statusText,
  } from "./deck";
  import { deck, follow } from "./store.svelte";
  import { choose, larger, smaller, textSize } from "./textSize.svelte";

  let filter = $state<Filter>("all");
  let selection = $state<string | null>(null);
  let now = $state(Date.now());

  onMount(() => {
    const stop = follow();
    const clock = setInterval(() => (now = Date.now()), 10_000);
    return () => {
      stop();
      clearInterval(clock);
    };
  });

  /// Ctrl+ (Cmd+ on a Mac keyboard) and Ctrl- change the text size, Ctrl0
  /// goes back to normal.
  function onKey(e: KeyboardEvent) {
    if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
    if (e.key === "+" || e.key === "=") choose(larger(textSize.current));
    else if (e.key === "-") choose(smaller(textSize.current));
    else if (e.key === "0") choose("normal");
    else return;
    e.preventDefault();
  }

  const all = $derived(deck.view?.agents ?? []);
  const shown = $derived(all.filter((a) => matches(filter, a.status)));
  // The selection stays on its agent while the list reorders; only when it
  // leaves the list does the first one take its place.
  const selected = $derived(shown.find((a) => a.id === selection) ?? shown[0] ?? null);
  const today = $derived(deck.view?.today_micro_usd ?? null);
</script>

<svelte:window onkeydown={onKey} />

<div class="window">
  <section class="list">
    <nav>
      {#each filters as f}
        <button class="chip" class:on={filter === f} aria-pressed={filter === f} onclick={() => (filter = f)}>
          {filterTitle(f)} {all.filter((a) => matches(f, a.status)).length}
        </button>
      {/each}
      <span class="spacer"></span>
      {#if today !== null && today > 0}
        <span class="cost" title={t("Estimate of Claude Code, not a billed amount.")}>
          {t("Today ≈ {amount}", { amount: costAmount(today) })}
        </span>
      {/if}
    </nav>
    {#if deck.view === null}
      <p class="empty note">{t("Connecting to the daemon …")}</p>
    {:else if !deck.view.connected}
      <p class="empty note">{deck.view.problem}</p>
    {:else if shown.length === 0}
      <p class="empty note">
        {all.length === 0
          ? t("No agent yet. Start Claude Code in a terminal.")
          : t("No agent in this selection.")}
      </p>
    {:else}
      <div class="grid">
        {#each shown as a (a.id)}
          <!-- A click anywhere on the card selects it; its buttons keep their own work. -->
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <div class="cell" onclick={() => (selection = a.id)} onfocusin={() => (selection = a.id)}>
            <AgentCard agent={a} {now} selected={a.id === selected?.id} />
          </div>
        {/each}
      </div>
    {/if}
    {#if deck.error}
      <p class="error">{deck.error}</p>
    {/if}
  </section>

  {#if selected}
    {@const a = selected}
    {@const fill = contextFill(a)}
    <aside>
      <div class="head">
        <StatusDot status={a.status} inTerminal={a.request?.state === "passed_through"} />
        <strong>{displayName(a)}</strong>
        <span class="spacer"></span>
        <span class="state" style="color: {statusColor(a.status)}">{statusText(a.status)}</span>
      </div>
      {#if a.branch}
        <div class="muted">{a.branch}</div>
      {/if}
      {#if a.request}
        <RequestCard request={a.request} />
      {/if}
      {#if a.last_prompt}
        <div class="section">
          <h3>{t("Last task")}</h3>
          <p class="prompt">{a.last_prompt}</p>
        </div>
      {/if}
      <div class="section">
        <h3>{t("Key figures")}</h3>
        <dl>
          <dt>{t("Context")}</dt>
          <dd>{contextText(a) ?? t("unknown")}</dd>
          <dt>{t("Turns")}</dt>
          <dd>{a.turns ?? t("unknown")}</dd>
          <dt>{t("Subagents")}</dt>
          <dd>{a.subagents}</dd>
          <dt>{t("Cost (estimate)")}</dt>
          <dd>{a.cost_micro_usd !== null ? costAmount(a.cost_micro_usd) : t("unknown")}</dd>
        </dl>
        {#if fill !== null}
          <ContextBar {fill} />
        {/if}
      </div>
      <div class="section">
        <h3>{t("History")}</h3>
        {#if a.history.length === 0}
          <p class="muted">{t("Nothing recorded yet.")}</p>
        {:else}
          <ol>
            {#each [...a.history].reverse() as entry}
              <li>
                <span class="when">{relativeShort(entry.at_ms, now)}</span>
                <span class="what">{historyText(entry.event)}</span>
              </li>
            {/each}
          </ol>
        {/if}
      </div>
    </aside>
  {/if}
</div>

<style>
  .window {
    display: flex;
    height: 100vh;
    min-width: calc(760px * var(--scale));
    background: var(--background);
  }
  .list {
    flex: 1;
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  nav {
    display: flex;
    gap: var(--space-2);
    align-items: center;
    padding: var(--space-4) var(--space-6);
    border-bottom: 1px solid var(--line);
  }
  .chip {
    padding: var(--space-1) var(--space-4);
    border: none;
    border-radius: 999px;
    background: var(--card);
    color: var(--text);
    font-size: var(--fs-12);
    white-space: nowrap;
  }
  .chip.on {
    background: var(--teal);
    color: var(--on-teal);
    font-weight: 600;
  }
  .spacer {
    flex: 1;
  }
  .cost,
  .muted {
    color: var(--secondary);
    font-size: var(--fs-12);
  }
  .cost {
    white-space: nowrap;
  }
  .muted {
    margin: 0;
  }
  .empty {
    margin: auto;
  }
  .error {
    margin: 0;
    padding: 0 var(--space-6) var(--space-3);
    font-size: var(--fs-12);
    color: var(--error);
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(calc(300px * var(--scale)), 1fr));
    gap: var(--space-5);
    padding: var(--space-6);
    overflow: auto;
    align-content: start;
    align-items: start;
  }
  .cell {
    min-width: 0;
    cursor: default;
  }
  aside {
    width: calc(340px * var(--scale));
    flex: none;
    overflow: auto;
    display: flex;
    flex-direction: column;
    gap: var(--space-header);
    padding: var(--space-6);
    background: var(--card);
    border-left: 1px solid var(--line);
  }
  .head {
    display: flex;
    align-items: center;
    gap: var(--space-3);
  }
  .head strong {
    font-size: var(--fs-16);
    font-weight: 600;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .state {
    font-size: var(--fs-12);
    white-space: nowrap;
  }
  .section {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }
  h3 {
    margin: 0;
    font-size: var(--fs-11);
    font-weight: 600;
    color: var(--secondary);
  }
  .prompt {
    margin: 0;
    font-size: var(--fs-13);
    white-space: pre-wrap;
    word-break: break-word;
    display: -webkit-box;
    -webkit-line-clamp: 8;
    line-clamp: 8;
    -webkit-box-orient: vertical;
    overflow: hidden;
    user-select: text;
  }
  dl {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: var(--space-2);
    margin: 0;
    font-size: var(--fs-12);
  }
  dt {
    color: var(--secondary);
  }
  dd {
    margin: 0;
    font-weight: 500;
    text-align: right;
  }
  ol {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: var(--space-1);
  }
  li {
    display: flex;
    align-items: baseline;
    gap: var(--space-3);
  }
  .when {
    flex: none;
    width: calc(48px * var(--scale));
    text-align: right;
    font-size: var(--fs-11);
    color: var(--secondary);
    font-variant-numeric: tabular-nums;
  }
  .what {
    font-size: var(--fs-12);
    color: var(--tertiary);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
</style>
