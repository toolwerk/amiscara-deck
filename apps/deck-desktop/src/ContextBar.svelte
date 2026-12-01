<script lang="ts">
  // The fill of the context window, with the share beside it.
  import { t } from "./i18n";

  let { fill }: { fill: number } = $props();
  const percent = $derived(Math.round(fill * 100));
</script>

<div class="context" role="img" aria-label={t("Context {percent} percent full", { percent })}>
  <div class="track"><div class="fill" style="width: {fill * 100}%"></div></div>
  <span>{t("Context {percent} %", { percent })}</span>
</div>

<style>
  .context {
    display: flex;
    align-items: center;
    gap: var(--space-3);
  }
  .track {
    flex: 1;
    height: 4px;
    border-radius: 999px;
    background: var(--line);
  }
  .fill {
    height: 100%;
    border-radius: 999px;
    background: var(--working);
  }
  span {
    font-size: var(--fs-11);
    color: var(--secondary);
  }
</style>
