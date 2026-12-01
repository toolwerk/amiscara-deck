// A window without a size of its own: it takes the width of the text size and
// the height of its content, up to a limit. The content is measured at its
// own height, never at the height of the window.
import { LogicalSize, getCurrentWindow } from "@tauri-apps/api/window";
import { scale } from "./textSize.svelte";
import { rearm } from "./store.svelte";

/// Fit the current window to `el`: `width` at the normal text size, the
/// height of `el` up to `maxHeight`. Returns the function that stops it.
export function fitWindow(el: HTMLElement, width: number, maxHeight: number): () => void {
  let last = 0;
  const fit = () => {
    const w = Math.round(width * scale());
    // Never higher than the screen leaves: the footer must stay on it.
    const limit = Math.max(200, Math.min(maxHeight, window.screen.availHeight - 16));
    el.style.maxHeight = `${limit}px`;
    const h = Math.min(Math.ceil(el.scrollHeight), limit);
    // A new height moves the content on the screen (on Windows the panel
    // keeps its bottom): answering buttons wait again.
    if (last !== 0 && h !== last) rearm();
    last = h;
    getCurrentWindow()
      .setSize(new LogicalSize(w, h))
      .catch(() => {});
  };
  const observer = new ResizeObserver(fit);
  observer.observe(el);
  // A new text size changes the width as well.
  const stop = $effect.root(() => {
    $effect(() => {
      scale();
      fit();
    });
  });
  return () => {
    observer.disconnect();
    stop();
  };
}
