// The way to today's page of "What happened" from elsewhere on the page: the Book's tab comes up with that page open at its
// end, and closing it goes back to where the player was.
import { scrollPage, scrolled } from "../shell/scroll";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { keptOf } from "./kept";

/** Whether the Book can be gone to. */
export const hasBook = (view: View): boolean => view.screens.some((s) => s.screen === "book") && partOpen(view, "book");

export function openToday(ctx: ScreenContext, view: View): void {
  if (!hasBook(view)) return;
  const kept = keptOf(ctx.actions), tab = ctx.visited.tab, at = scrolled();
  const hand = document.activeElement as HTMLElement | null;
  kept.toToday = true;
  kept.home = () => {
    ctx.visited.tab = tab;
    ctx.done();
    scrollPage(at);
    if (hand?.isConnected) hand.focus({ preventScroll: true });
  };
  ctx.visited.tab = "book";
  ctx.done();
}
