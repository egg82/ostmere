// What a sound says, for somebody who can't hear it (SC64): a short line that lies over the page without moving it,
// in the lowest gap that leaves every control clear, read out politely.
import { readingMs } from "../../game/story/reading";
import { el, setText } from "../../ui/dom";

const CONTROLS = "button, a[href], input, select, textarea, summary, [role=button]";
const STEP = 4;

export interface Box { top: number; bottom: number; left: number; right: number }

/** The top of the lowest gap of this height between the controls in its column, or null where there is none. */
export function gapFor(height: number, column: { left: number; right: number }, viewport: number, controls: readonly Box[]): number | null {
  const across = controls.filter((c) => c.right > column.left && c.left < column.right && c.bottom > c.top);
  for (let top = viewport - height - STEP; top >= 0; top -= STEP) {
    if (across.every((c) => c.bottom <= top || c.top >= top + height)) return top;
  }
  return null;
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
    const controls = [...document.querySelectorAll<HTMLElement>(CONTROLS)].map((c) => c.getBoundingClientRect()).filter((r) => r.height > 0);
    const box = node.getBoundingClientRect();
    const top = gapFor(box.height, box, document.documentElement.clientHeight, controls);
    node.style.top = top === null ? "" : `${top}px`;
  };
  addEventListener("scroll", place, { capture: true, passive: true });
  addEventListener("resize", place);
  return {
    node,
    show(words) {
      const line = el("p", "sound-caption");
      setText(line, words);
      node.append(line);
      place();
      setTimeout(() => { line.remove(); place(); }, readingMs(words));
    },
  };
}
