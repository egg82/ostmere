// Start on a card that is a line of the mix: the player's hands do it once, before what waits in the queue, as a tap has them at once. Null: it can't be, or is asked already.
import type { Wire } from "../../api/reset";
import { entryOf, setQueue, withCard } from "../queue/entries";
import type { Action } from "../shell/actions";
import type { View } from "../shell/screen";
import { held, inHand } from "./facts";

export function runOnce(view: View, card: Wire["Card"]): Action | null {
  if (card.queue_as !== "run" || card.blocked || view.queued.some((q) => q.kind === "run" && q.card === card.card)) return null;
  return setQueue([{ kind: "run", card: card.card, times: 1, before_rules: false }, ...view.queued.map(entryOf)], true);
}

/** The card at the end of Next. What is begun of it, by others too, is taken up where it stands. */
export const inNext = (view: View, card: Wire["Card"]): Action | null => withCard(view, card);

/** It waits its turn in Next, where a tap would add no second. */
export const waits = (view: View, card: Wire["Card"]): boolean => view.queued.some((q, n) => q.kind !== "mix" && q.card === card.card && n !== view.queued_on);

/** Other work has the hands, and nothing else keeps it. */
export const handsBusy = (view: View, card: Wire["Card"]): boolean => !card.no_room && held(view, card) && inHand(view) !== undefined;

/** What a tap of it sends while other work has the hands: its place in Next. Null where that isn't what keeps it, or it can't go there. */
export const tapInNext = (view: View, card: Wire["Card"]): Action | null =>
  (card.may_queue && handsBusy(view, card) && !waits(view, card) ? inNext(view, card) : null);
