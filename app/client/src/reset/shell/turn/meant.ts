// What a press meant that puts one card or mix into the list, and the list a view makes of it: the one the press is sent with,
// and the one made again at its turn.
import { entryOf, setQueue, withCard, type Entry } from "../../queue/entries";
import { going } from "../../work/facts";
import { runOnce } from "../../work/run";
import type { Action } from "../actions";
import type { View } from "../screen";

type Until = Extract<Entry, { kind: "mix" }>["until"];

/** A card started now or put last, or a mix put last with what ends it. */
export type Meant = { card: string; put: "now" | "last" } | { mix: string; until: Until };

/** Null: the view's card can't be put there so. */
export function made(view: View, meant: Meant): Action | null {
  if ("mix" in meant) return setQueue([...view.queued.map(entryOf), { kind: "mix", ...meant }]);
  const card = view.cards.find((c) => c.card === meant.card);
  if (!card) return null;
  return meant.put === "now" ? runOnce(view, card) : withCard(view, card, going(view, card));
}
