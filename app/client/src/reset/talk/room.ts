// What of the page is in sight, for the box of the lessons (notes.ts): the screen, the panel that scrolls, and the strip.
import { wide } from "../frame/scroll";
import type { Box } from "./place";

export const rectOf = (n: Element): Box => n.getBoundingClientRect();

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
export function seenFor(node: HTMLElement, screen: Box): Box {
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

export type Beyond = "above" | "below";
/** Past which edge of what is seen a thing lies that is on this page and out of sight; null: beside it, on a part turned away. */
export function beyond(node: HTMLElement, screen: Box): Beyond | null {
  const r = rectOf(node), seen = seenFor(node, screen);
  if (r.left >= seen.left + seen.width || r.left + r.width <= seen.left) return null;
  return r.top + r.height / 2 < seen.top + seen.height / 2 ? "above" : "below";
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

export const newestOn = (strip: HTMLElement): Element => strip.querySelector(".lines")?.lastElementChild ?? strip;

export function shownWhole(strip: HTMLElement): boolean {
  const r = rectOf(strip), seen = seenFor(strip, seenScreen());
  return !strip.parentElement?.closest("[hidden], [inert]") && !strip.hidden && r.height > 0 && r.top >= seen.top && r.top + r.height <= seen.top + seen.height;
}

/** A scene or an open sheet has the page, the settings', the editor's and what a button opens over the page too: no note is up. */
export const covered = (): boolean => document.querySelector(".scene-screen, .end-screen, .sm-sheet") !== null
  || Array.from(document.querySelectorAll<HTMLDialogElement>("dialog")).some((d) => d.open)
  || Array.from(document.querySelectorAll(".mt-shade:not([hidden]), [popover]:not([hidden])")).some((n) => !n.closest("[hidden]"));

/** What there is to read on the page: each thing with words of its own, but for one that only a screen reader has. */
export function readable(): HTMLElement[] {
  // by the text nodes, once over the page: to read each element's words at every level costs many times as much
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), worded = new Set<HTMLElement>();
  for (let t = walk.nextNode(); t; t = walk.nextNode()) if (/\S/.test((t as Text).data) && t.parentElement !== document.body) worded.add(t.parentElement!);
  return Array.from(worded).filter((n) => {
    const r = rectOf(n);
    return r.width > 1 && r.height > 1 && n.checkVisibility?.({ visibilityProperty: true, opacityProperty: true }) !== false;
  });
}
