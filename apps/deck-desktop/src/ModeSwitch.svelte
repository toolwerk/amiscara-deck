<script lang="ts">
  // "In Deck | Automatic | In Terminal", with a sentence about the chosen one,
  // as on the Mac (`Views/ModeSwitchView.swift`). Without a connection there is
  // nothing to switch.
  import { t } from "./i18n";
  import { modeCaption, modeTitle, modes } from "./deck";
  import { deck, setMode } from "./store.svelte";

  const settings = $derived(deck.view?.connected ? (deck.view.settings ?? null) : null);
</script>

<div class="mode">
  <div class="segments" role="radiogroup" aria-label={t("Answer approvals")}>
    {#each modes as m}
      {@const on = settings?.mode === m}
      <button
        class:on
        role="radio"
        aria-checked={on}
        disabled={settings === null}
        onclick={() => setMode(m)}
      >
        {modeTitle(m)}
      </button>
    {/each}
  </div>
  {#if settings}
    <div class="caption">{modeCaption(settings.mode)}</div>
  {/if}
</div>

<style>
  .mode {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }
  .segments {
    display: flex;
    gap: var(--space-hair);
    padding: var(--space-tight);
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: var(--radius-card);
  }
  .segments button {
    flex: 1;
    min-height: var(--button-height);
    border: none;
    border-radius: var(--radius-segment);
    background: none;
    font-size: var(--fs-13);
    font-weight: 500;
    color: var(--secondary);
  }
  .segments button.on {
    background: var(--line);
    font-weight: 600;
    color: var(--text);
  }
  .caption {
    padding: 0 var(--space-1);
    font-size: var(--fs-11);
    color: var(--secondary);
  }
</style>
