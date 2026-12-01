<script lang="ts">
  // One agent, as on the Mac (`Views/AgentCardView.swift`): mark, name and
  // state, the detail line, the request, the context while it works.
  import ContextBar from "./ContextBar.svelte";
  import RequestCard from "./RequestCard.svelte";
  import StatusDot from "./StatusDot.svelte";
  import {
    type Agent,
    codexTag,
    contextFill,
    detailLine,
    displayName,
    stateText,
    statusColor,
  } from "./deck";
  import { deck } from "./store.svelte";

  let {
    agent: a,
    now,
    selected = false,
  }: { agent: Agent; now: number; selected?: boolean } = $props();

  const fill = $derived(contextFill(a));
  const detail = $derived(detailLine(a));
</script>

<div class="card" class:waiting={a.status === "blocked"} class:selected>
  <div class="head">
    <StatusDot status={a.status} inTerminal={a.request?.state === "passed_through"} />
    <span class="name">{displayName(a)}</span>
    <span class="state" style="color: {statusColor(a.status)}">{stateText(a, now)}</span>
  </div>
  {#if detail}
    <div class="detail">{detail}</div>
  {/if}
  {#if a.request}
    <RequestCard request={a.request} />
  {/if}
  {#if fill !== null && a.status === "working"}
    <ContextBar {fill} />
  {/if}
  {#if a.tool === "codex"}
    <span class="tag">{codexTag(a, deck.view?.settings ?? null)}</span>
  {/if}
</div>

<style>
  .card {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    padding: var(--space-5);
    background: var(--card);
    border: 1px solid transparent;
    border-radius: var(--radius-card);
    min-width: 0;
    text-align: left;
  }
  .card.waiting {
    border-color: var(--amber);
  }
  .card.selected {
    box-shadow: inset 0 0 0 2px var(--teal);
  }
  .head {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    min-width: 0;
  }
  .name {
    font-size: var(--fs-14);
    font-weight: 600;
    color: var(--text);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .state {
    margin-left: auto;
    padding-left: var(--space-3);
    font-size: var(--fs-12);
    white-space: nowrap;
  }
  .detail {
    font-size: var(--fs-12);
    color: var(--secondary);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .tag {
    align-self: flex-start;
    font-size: var(--fs-11);
    color: var(--secondary);
    padding: var(--space-hair) var(--space-2);
    border: 1px solid var(--control);
    border-radius: 6px;
  }
</style>
