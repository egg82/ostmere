// What a sound says, for somebody who can't hear it (SC64): a short line that lies over the page without moving it, read out
// politely. A scene has it over the lower edge of its picture, clear of its lines; elsewhere it is in the lowest gap that
// leaves every control and every foot clear. Never over the store's line or the newest words.
import { readingMs } from "../../game/story/reading";
import { el, setText } from "../../ui/dom";

const CONTROLS = "button, a[href], input, select, textarea, summary, [role=button]";
/** What sticks to the bottom: covering any of one is worse than covering a control. */
const FEET = ".tab-bar, .th-foot, .party-foot, .foot-bar, .mt-under";
const FOOT_WEIGHT = 1000;
/** The store's line, the strip's newest words are never covered, nor a note at its foot: any control gives way first. Finite, as nought times
 * Infinity is no number. */
const WORDS_WEIGHT = 1e9;
const PICTURE = ".scene-screen > .picture:not([hidden]), .end-screen > .picture:not([hidden])";
const STEP = 4;
/** A control's focus ring stands this far out of it. */
const RING = 6;

export interface Box { top: number; bottom: number; left: number; right: number; weight?: number }

/** The top of the lowest gap of this height between the controls in its column. Where there is none, as with large text
 * on a full page, the place that covers the least of them. */
export function gapFor(height: number, column: { left: number; right: number }, viewport: number, controls: readonly Box[]): number {
  const across = controls.filter((c) => c.right > column.left && c.left < column.right && c.bottom > c.top);
  let best = 0, least = Infinity;
  for (let top = viewport - height - STEP; top >= 0 && least > 0; top -= STEP) {
    const covered = across.reduce((sum, c) => sum + (c.weight ?? 1) * Math.max(0, Math.min(c.bottom, top + height) - Math.max(c.top, top)), 0);
    if (covered < least) { best = top; least = covered; }
  }
  return best;
}

/** Shows these one after another, each for as long as it takes to read. One that is no longer `listed` when its turn comes is
 * left out. */
export function inTurn(turns: readonly Turn[], show: (words: string) => void, later: (next: () => void, ms: number) => void): void {
  const [turn, ...rest] = turns;
  if (!turn) return;
  if (!turn.listed()) { inTurn(rest, show, later); return; }
  show(turn.words);
  later(() => inTurn(rest, show, later), readingMs(turn.words));
}

export interface Turn { words: string; listed: () => boolean }

export interface Captions {
  readonly node: HTMLElement;
  show(words: string): void;
  inTurn(turns: readonly Turn[]): void;
  /** The screen under it has changed. */
  place(): void;
}

export function captions(): Captions {
  // the live region is in the page from the start: a screen reader misses the first words of one added with them
  const node = el("div", "sound-captions");
  node.setAttribute("role", "status");
  const all = (selector: string) => [...document.querySelectorAll<HTMLElement>(selector)];
  const boxes = (found: readonly Element[], ring: number, weight: number) => found
    .map((c) => c.getBoundingClientRect()).filter((r) => r.height > 0)
    .map((r) => ({ top: r.top - ring, bottom: r.bottom + ring, left: r.left, right: r.right, weight }));
  const place = () => {
    if (node.childElementCount === 0) return;
    const picture = document.querySelector<HTMLElement>(PICTURE)?.getBoundingClientRect();
    node.style.left = picture ? `${picture.left}px` : "";
    node.style.right = picture ? `${document.documentElement.clientWidth - picture.right}px` : "";
    node.style.maxHeight = picture ? `${picture.height}px` : "";
    const box = node.getBoundingClientRect();
    // a note at the strip's foot counts as reaching the window's foot, so that a caption goes above it
    const noted = boxes(all(".note.at-foot:not([hidden])"), 0, WORDS_WEIGHT).map((n) => ({ ...n, bottom: document.documentElement.clientHeight }));
    node.style.top = `${picture ? Math.max(picture.top, picture.bottom - box.height - STEP)
      : gapFor(box.height, box, document.documentElement.clientHeight, [...noted, ...boxes(all(CONTROLS), RING, 1), ...boxes(all(FEET), 0, FOOT_WEIGHT),
        ...boxes([...all(".low-line"), ...all(".strip > .lines").flatMap((l) => l.lastElementChild ?? [])], 0, WORDS_WEIGHT)])}px`;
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
  const show = (words: string) => {
    const line = el("p", "sound-caption");
    setText(line, words);
    node.append(line);
    place();
    if (!watching) watching = window.setTimeout(watch, 200);
    setTimeout(() => { line.remove(); place(); }, readingMs(words));
  };
  return { node, show, place, inTurn: (turns) => inTurn(turns, show, (next, ms) => { setTimeout(next, ms); }) };
}
