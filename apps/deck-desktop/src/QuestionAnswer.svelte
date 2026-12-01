<script lang="ts">
  // A question of an agent with its choices, answered right in the card, as on
  // the Mac (`Views/QuestionAnswerView.swift`). One question at a time; the
  // question stays open where the agent runs too, whoever answers first counts.
  import { t } from "./i18n";
  import { type Request, questionPosition, requestTitle } from "./deck";
  import {
    deck,
    answerQuestion,
    canAnswer,
    isPicked,
    isStepPicked,
    nextQuestion,
    pick,
    previousQuestion,
    step,
  } from "./store.svelte";
  import { ARM_MS } from "./arm";

  let { request: r }: { request: Request } = $props();

  const q = $derived(step(r));
  const count = $derived(r.questions.length);
  const last = $derived(q + 1 >= count);
  const question = $derived(r.questions[q]);

  // As with Allow: the answer waits a moment after the question appears.
  let armed = $state<string | null>(null);
  const key = $derived(`${r.id}:${q}:${deck.arm}`);
  $effect(() => {
    const k = key;
    armed = null;
    const timer = setTimeout(() => (armed = k), ARM_MS);
    return () => clearTimeout(timer);
  });
</script>

<div class="question">
  <div class="top">
    <span class="intro">{requestTitle(r.tool_name)}</span>
    {#if count > 1}
      <span class="position">{questionPosition(q, count)}</span>
    {/if}
  </div>
  {#if question}
    <div class="choices">
      <div class="text">{question.question}</div>
      {#if question.multi_select}
        <div class="small">{t("Several possible")}</div>
      {/if}
      {#each question.options as option, o}
        {@const on = isPicked(r, q, o)}
        <button
          class="option"
          class:on
          role={question.multi_select ? "checkbox" : "radio"}
          aria-checked={on}
          onclick={() => pick(r, q, o)}
        >
          <span class="mark" class:multi={question.multi_select} aria-hidden="true"></span>
          <span class="words">
            <span class="label">{option.label}</span>
            {#if option.description}
              <span class="small">{option.description}</span>
            {/if}
          </span>
        </button>
      {/each}
    </div>
  {/if}
  <div class="buttons">
    {#if q > 0}
      <button class="secondary" onclick={() => previousQuestion(r)}>{t("Back")}</button>
    {/if}
    {#if last}
      <button class="primary" disabled={!canAnswer(r) || armed !== key} onclick={() => answerQuestion(r)}>
        {t("Answer")}
      </button>
    {:else}
      <button class="primary" disabled={!isStepPicked(r)} onclick={() => nextQuestion(r)}>{t("Next")}</button>
    {/if}
  </div>
  <div class="small">{t("To give an answer of your own, type it in the program the agent runs in.")}</div>
</div>

<style>
  .question {
    display: flex;
    flex-direction: column;
    gap: var(--space-5);
  }
  .top {
    display: flex;
    align-items: baseline;
    gap: var(--space-3);
  }
  .intro {
    font-size: var(--fs-12);
    font-weight: 600;
    color: var(--waiting);
  }
  .position {
    margin-left: auto;
    font-size: var(--fs-11);
    color: var(--secondary);
  }
  .choices {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }
  .text {
    font-size: var(--fs-13);
    font-weight: 500;
    color: var(--text);
  }
  .small {
    font-size: var(--fs-11);
    color: var(--secondary);
  }
  .option {
    display: flex;
    align-items: baseline;
    gap: var(--space-3);
    padding: var(--space-3);
    background: var(--inset);
    border: 1px solid transparent;
    border-radius: var(--radius-box);
    text-align: left;
  }
  .option.on {
    border-color: var(--teal);
  }
  .mark {
    flex: none;
    box-sizing: border-box;
    width: calc(13px * var(--scale));
    height: calc(13px * var(--scale));
    border: 1.5px solid var(--secondary);
    border-radius: 50%;
    align-self: center;
  }
  .mark.multi {
    border-radius: 3px;
  }
  .on .mark {
    border-color: var(--teal);
    background: radial-gradient(circle, var(--teal) 45%, transparent 50%);
  }
  .on .mark.multi {
    background: var(--teal);
  }
  .words {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .label {
    font-size: var(--fs-13);
    color: var(--text);
  }
  .buttons {
    display: flex;
    gap: var(--space-3);
  }
  .buttons button {
    flex: 1;
  }
</style>
