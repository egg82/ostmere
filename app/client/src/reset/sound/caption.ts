// What a sound says, for somebody who can't hear it (SC64): a short line that lies over the page without moving it,
// in the lowest gap that leaves every control clear, read out politely.
import { readingMs } from "../../game/story/reading";
import { el, setText } from "../../ui/dom";

const CONTROLS = "button, a[href], input, select, textarea, summary, [role=button]";
const STEP = 4;
/** A control's focus ring stands this far out of it. */
const RING = 6;

export interface Box { top: number; bottom: number; left: number; right: number }

/** The top of the lowest gap of this height between the controls in its column. Where there is none, as with large text
 * on a full page, the place that covers the least of them. */
export function gapFor(height: number, column: { left: number; right: number }, viewport: number, controls: readonly Box[]): number {
  const across = controls.filter((c) => c.right > column.left && c.left < column.right && c.bottom > c.top);
  let best = 0, least = Infinity;
  for (let top = viewport - height - STEP; top >= 0 && least > 0; top -= STEP) {
    const covered = across.reduce((sum, c) => sum + Math.max(0, Math.min(c.bottom, top + height) - Math.max(c.top, top)), 0);
    if (covered < least) { best = top; least = covered; }
  }
  return best;
}

export interface Captions {
  readonly node: HTMLElement;
  show(words: string): void;
}

export function captions(): Captions {
  // the live region is in the page from the start: a screen reader misses the first words of one added with them
  const node = el("div", "sound-captions");
  node.setAttribute("role", "status");
  const place = () => {
    if (node.childElementCount === 0) return;
    const controls = [...document.querySelectorAll<HTMLElement>(CONTROLS)].map((c) => c.getBoundingClientRect()).filter((r) => r.height > 0)
      .map((r) => ({ top: r.top - RING, bottom: r.bottom + RING, left: r.left, right: r.right }));
    const box = node.getBoundingClientRect();
    node.style.top = `${gapFor(box.height, box, document.documentElement.clientHeight, controls)}px`;
  };
  // the screen under it lays itself out, scrolls and changes while the caption is up
  let watching = 0;
  const watch = () => {
    watching = 0;
    if (node.childElementCount === 0) return;
    place();
    watching = window.setTimeout(watch, 200);
  };
  addEventListener("scroll", place, { capture: true, passive: true });
  return {
    node,
    show(words) {
      const line = el("p", "sound-caption");
      setText(line, words);
      node.append(line);
      place();
      if (!watching) watching = window.setTimeout(watch, 200);
      setTimeout(() => { line.remove(); place(); }, readingMs(words));
    },
  };
}
