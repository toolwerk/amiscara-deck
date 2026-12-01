<script lang="ts">
  // The mark of a state, as on the Mac (`Views/StatusDot.swift`). The shapes
  // differ as well as the colors: working is a filled circle, waiting a rounded
  // square, done a ring, error a diamond, idle a dash, ended a faint ring.
  import { type Status, statusColor } from "./deck";

  let { status, inTerminal = false }: { status: Status; inTerminal?: boolean } = $props();
</script>

<span class="dot" aria-hidden="true">
  <span class="shape {status}" class:terminal={inTerminal} style="--c: {statusColor(status)}"></span>
</span>

<style>
  .dot {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: calc(10px * var(--scale));
    height: calc(10px * var(--scale));
    flex: none;
  }
  .shape {
    box-sizing: border-box;
    width: 100%;
    height: 100%;
  }
  .working {
    border-radius: 50%;
    background: var(--c);
  }
  .blocked {
    border-radius: 2px;
    background: var(--c);
  }
  /* Waiting in the terminal: dashed instead of filled. */
  .blocked.terminal {
    background: none;
    border: 2px dashed var(--c);
  }
  .done {
    border-radius: 50%;
    border: 2px solid var(--c);
  }
  .error {
    width: calc(8px * var(--scale));
    height: calc(8px * var(--scale));
    background: var(--c);
    transform: rotate(45deg);
  }
  .idle {
    width: 100%;
    height: calc(3px * var(--scale));
    border-radius: 999px;
    background: var(--c);
  }
  .exited {
    border-radius: 50%;
    border: 1.5px solid var(--c);
    opacity: 0.5;
  }
</style>
