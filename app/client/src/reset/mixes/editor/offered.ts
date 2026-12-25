// What could be added to the mix.
import type { Wire } from "../../../api/reset";
import type { View } from "../../shell/screen";
import { holds, keyOf, refOf, type Part, type Ref } from "../shares";

/** Cards that a mix can take in, nobody is picked for and aren't in `others`, another day's jobs, and the mixes that don't hold this one, that aren't in it yet. */
export function offered(view: View, mix: Wire["Mix"], parts: readonly Part[], others: readonly string[]): Ref[] {
  const inside = new Set(parts.map((p) => keyOf(refOf(p))));
  const all: Ref[] = [
    ...view.cards.filter((c) => c.mixable && c.most === 0 && !others.includes(c.card)).map((c): Ref => ({ kind: "card", id: c.card })),
    ...view.mixes.filter((m) => m.retired === null && !holds(view.mixes, m.mix, mix.mix)).map((m): Ref => ({ kind: "mix", id: m.mix })),
  ];
  return all.filter((r) => !inside.has(keyOf(r)));
}

/** The cards that make a store and that a mix can take in, those in it too (SC40). */
export const makersOf = (view: View, store: string, others: readonly string[]): Ref[] =>
  (view.stores.find((s) => s.store === store)?.made_by ?? []).filter((id) => !others.includes(id) && view.cards.find((c) => c.card === id)?.mixable).map((id) => ({ kind: "card", id }));
