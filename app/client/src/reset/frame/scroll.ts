// What scrolls: on a wide page the column the screens stand in, and the window where the page is one column (css/frame.css).
import { RAIL, UPRIGHT } from "../../ui/layout";

export const wide = (): boolean => window.matchMedia(RAIL).matches;
export const phone = (): boolean => window.matchMedia(UPRIGHT).matches;

const column = (): HTMLElement | null => (wide() ? document.querySelector<HTMLElement>(".game > .panel") : null);

export const scrolled = (): number => column()?.scrollTop ?? window.scrollY;

export function scrollPage(to: number): void {
  const node = column();
  if (node) node.scrollTop = to;
  else window.scrollTo(0, to);
}

export function scrollPageBy(by: number): void {
  const node = column();
  if (node) node.scrollTop += by;
  else window.scrollBy(0, by);
}

/** What is too short to scroll this much further is made longer, under all there is on it: `screen` in its column, or the page. */
export function lengthen(screen: HTMLElement, by: number): void {
  const node = column();
  if (!node) {
    document.body.style.minHeight = `${document.documentElement.scrollHeight + by}px`;
    return;
  }
  const room = node.getBoundingClientRect().bottom - parseFloat(getComputedStyle(node).paddingBottom) - screen.getBoundingClientRect().bottom;
  screen.style.minHeight = `${screen.offsetHeight + Math.max(0, room) + by}px`;
}
