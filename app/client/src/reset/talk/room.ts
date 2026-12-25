// What of the page is in sight, for the box of the lessons (notes.ts): the screen, the panel that scrolls, and the strip.
import { wide } from "../frame/scroll";
import type { Box } from "./place";

export const rectOf = (n: Element): Box => n.getBoundingClientRect();

export const boxOf = (n: Element): Box => {
  const { left, top, width, height } = rectOf(n);
  return { left, top, width, height };
};

/** The part of one box that lies inside another. */
export function clip(a: Box, b: Box): Box {
  const left = Math.max(a.left, b.left), top = Math.max(a.top, b.top);
  return { left, top, width: Math.max(0, Math.min(a.left + a.width, b.left + b.width) - left), height: Math.max(0, Math.min(a.top + a.height, b.top + b.height) - top) };
}

/** The screen but for the bars that lie over what scrolls under them (talk/sight.ts). On a wide page there are none. */
export function seenScreen(): Box {
  let top = 0, bottom = 0;
  for (const bar of document.querySelectorAll<HTMLElement>(".goal-bar, .tabs")) {
    const at = getComputedStyle(bar).position;
    if (at === "fixed") bottom += bar.offsetHeight || 0;
    else if (at === "sticky") top += bar.offsetHeight || 0;
  }
  return { left: 0, top, width: document.documentElement.clientWidth, height: window.innerHeight - top - bottom };
}

/** The screen, or what of it the panel shows for something that scrolls inside the panel. */
function seenFor(node: HTMLElement, screen: Box): Box {
  const panel = wide() ? document.querySelector<HTMLElement>(".game > .panel") : null;
  return panel?.contains(node) ? clip(screen, rectOf(panel)) : screen;
}

export function inSight(node: HTMLElement, screen: Box): boolean {
  const r = rectOf(node);
  // a thing in a bar is in sight, though the bar lies over the rest
  const seen = node.closest(".tabs") ? { left: 0, top: 0, width: screen.width, height: window.innerHeight } : seenFor(node, screen);
  return r.top < seen.top + seen.height && r.top + r.height >= seen.top && r.left < seen.left + seen.width && r.left + r.width > seen.left
    && !(r.height > 0 && under(node, clip(r, seen)));
}

/** Whether a phone's pinned strip, or its hands strip, lies over all of what the screen would show of it. */
function under(node: HTMLElement, at: Box): boolean {
  return [stripNode(), document.querySelector<HTMLElement>(".th-foot")].some((bar) => {
    if (!bar || bar.contains(node) || !["sticky", "fixed"].includes(getComputedStyle(bar).position)) return false;
    const b = rectOf(bar);
    return b.left < at.left + at.width && at.left < b.left + b.width && b.top <= at.top && b.top + b.height >= at.top + at.height;
  });
}

export const stripNode = (): HTMLElement | null => document.querySelector<HTMLElement>(".strip");
/** The page has no strip on it: none, or one put away. */
export const noStrip = (): boolean => { const strip = stripNode(); return !strip || rectOf(strip).height === 0; };
export const newestOn = (strip: HTMLElement | null): Element | null => strip?.querySelector(".lines")?.lastElementChild ?? strip;

export function shownWhole(strip: HTMLElement): boolean {
  const r = rectOf(strip), seen = seenFor(strip, seenScreen());
  return !strip.parentElement?.closest("[hidden], [inert]") && !strip.hidden && r.height > 0 && r.top >= seen.top && r.top + r.height <= seen.top + seen.height;
}

export const sheetUp = (): boolean => Array.from(document.querySelectorAll<HTMLDialogElement>("dialog")).some((d) => d.open);

/** Whether `strip` is what is on top where the two meet, whatever `box` lies there. */
export function beneath(n: HTMLElement, strip: HTMLElement, box: HTMLElement): boolean {
  const a = rectOf(n), b = rectOf(strip);
  const x = (Math.max(a.left, b.left) + Math.min(a.left + a.width, b.left + b.width)) / 2;
  const y = (Math.max(a.top, b.top) + Math.min(a.top + a.height, b.top + b.height)) / 2;
  return strip.contains(document.elementsFromPoint(x, y).find((e) => !box.contains(e)) ?? null);
}
