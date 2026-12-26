// Reads the game again while the page is open: as the next thing in it is due to end, every STEADY_MS besides, and when the page is shown
// again. A page nobody has touched for IDLE_MS asks every IDLE_STEADY_MS besides what is due, and at once when it is touched again.
import { onTouch } from "../app/touch";
import type { View } from "./shell/screen";
import type { Actions } from "./shell/actions";
import type { Held } from "./shell/held";

const STEADY_MS = 10_000;
const IDLE_MS = 5 * 60_000;
const IDLE_STEADY_MS = 60_000;
/** The view's seconds are whole, so what is due by them may be up to a second away. */
const LEAST_MS = 1000;

/** `idle`: nobody has touched the page for IDLE_MS, and nothing due is asked for sooner than STEADY_MS. */
export function untilNext(view: View, idle = false): number {
  // Only the run the hands are on ends by itself: one that stands would be asked for without end.
  const run = view.queued_on === null ? undefined : view.queued[view.queued_on];
  const ends = view.cards.flatMap((c) => [c.ready_at, c.back_at, c.goes_at]).filter((t) => t !== null).map((t) => t - view.at);
  if (run?.kind === "run") ends.push(run.work - run.done_work);
  return Math.max(idle ? STEADY_MS : LEAST_MS, Math.min(idle ? IDLE_STEADY_MS : STEADY_MS, ...ends.map((s) => s * 1000)));
}

export function keepUp(held: Held, actions: Actions): void {
  let timer: number | undefined;
  let touched = Date.now();
  const idle = (): boolean => Date.now() - touched >= IDLE_MS;
  const again = (ms: number): void => {
    window.clearTimeout(timer);
    timer = window.setTimeout(ask, ms);
  };
  const ask = (): void => {
    if (document.visibilityState === "hidden") return;
    actions.open().catch(() => { again(STEADY_MS); });
  };
  held.onChange((sent) => { if (sent.kind === "view") again(untilNext(sent.view, idle())); });
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && held.view) ask(); });
  onTouch(() => {
    const wake = idle() && held.view;
    touched = Date.now();
    if (wake) ask();
  });
}
