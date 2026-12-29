// While a card's time is written in seconds, it is counted: a job's under an hour (869), when it goes by itself under a minute.
import type { ScreenContext, View } from "../shell/screen";
import { endsOf } from "./facts";

const COUNT_MS = 1000;
/** How often a hurt's longer time is written again. */
const HURT_MS = 30_000;

/** To be called with each view drawn: `again` draws it once more in a second, while there is something to count. */
export function counter(ctx: ScreenContext, again: () => void): (view: View) => void {
  let timer: number | undefined;
  return (view) => {
    window.clearTimeout(timer);
    const due = (times: (number | null)[], under: number): boolean => times.some((t) => t !== null && t > ctx.now() && t - ctx.now() < under);
    const lain = view.down.map((x) => x.bed_until);
    if (due([...lain, ...view.cards.flatMap((c) => [endsOf(c), c.back_at])], 3600) || due(view.cards.map((c) => c.goes_at), 60)) timer = window.setTimeout(again, COUNT_MS);
    else if (due(lain, Infinity)) timer = window.setTimeout(again, HURT_MS);
  };
}
