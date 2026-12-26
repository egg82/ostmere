// While something on a card has under a minute to go, its seconds are counted.
import type { ScreenContext, View } from "../shell/screen";
import { endsOf } from "./facts";

const COUNT_MS = 1000;

/** To be called with each view drawn: `again` draws it once more in a second, while there is something to count. */
export function counter(ctx: ScreenContext, again: () => void): (view: View) => void {
  let timer: number | undefined;
  return (view) => {
    window.clearTimeout(timer);
    const left = view.cards.flatMap((c) => [endsOf(view, c), c.goes_at]).filter((t) => t !== null).map((t) => t - ctx.now());
    if (left.some((s) => s > 0 && s < 60)) timer = window.setTimeout(again, COUNT_MS);
  };
}
