// Start on a card that is a line of the mix: the player's hands do it once, after what they are already asked to do. Null: it can't be, or is asked already.
import type { Wire } from "../../api/reset";
import { withCard } from "../queue/entries";
import type { Action } from "../shell/actions";
import type { View } from "../shell/screen";

export function runOnce(view: View, card: Wire["Card"]): Action | null {
  if (card.queue_as !== "run" || card.blocked || view.queued.some((q) => q.kind === "run" && q.card === card.card)) return null;
  return withCard(view, card, false);
}
