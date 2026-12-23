// Start on a card that is a line of the mix: the player's hands do it once, before what waits in the queue, as a tap has them at once. Null: it can't be, or is asked already.
import type { Wire } from "../../api/reset";
import { entryOf, setQueue } from "../queue/entries";
import type { Action } from "../shell/actions";
import type { View } from "../shell/screen";

export function runOnce(view: View, card: Wire["Card"]): Action | null {
  if (card.queue_as !== "run" || card.blocked || view.queued.some((q) => q.kind === "run" && q.card === card.card)) return null;
  return setQueue([{ kind: "run", card: card.card }, ...view.queued.map(entryOf)], true);
}
