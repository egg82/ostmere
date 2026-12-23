// Reads the game again while the page is open: as the next thing in it is due to end, every STEADY_MS besides, and when the page is shown again.
import type { View } from "./shell/screen";
import type { Actions } from "./shell/actions";
import type { Held } from "./shell/held";

const STEADY_MS = 10_000;
/** The view's seconds are whole, so what is due by them may be up to a second away. */
const LEAST_MS = 1000;

export function untilNext(view: View): number {
  const run = view.queued[0];
  const ends = view.cards.flatMap((c) => [c.ready_at, c.back_at]).filter((t) => t !== null).map((t) => t - view.at);
  if (run?.kind === "run") ends.push(run.work - run.done_work);
  return Math.max(LEAST_MS, Math.min(STEADY_MS, ...ends.map((s) => s * 1000)));
}

export function keepUp(held: Held, actions: Actions): void {
  let timer: number | undefined;
  const again = (ms: number): void => {
    window.clearTimeout(timer);
    timer = window.setTimeout(ask, ms);
  };
  const ask = (): void => {
    if (document.visibilityState === "hidden") return;
    actions.open().catch(() => { again(STEADY_MS); });
  };
  held.onChange((sent) => { if (sent.kind === "view") again(untilNext(sent.view)); });
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible" && held.view) ask(); });
}
