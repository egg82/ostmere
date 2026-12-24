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
