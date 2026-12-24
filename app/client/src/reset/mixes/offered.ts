// Which tiles the page shows: the mix's own, the cards that make a store, or what could be added.
import type { Wire } from "../../api/reset";
import type { View } from "../shell/screen";
import { holds, keyOf, refOf, type Part, type Ref } from "./shares";

export type Showing = { kind: "mix" } | { kind: "add" } | { kind: "store"; store: string };

/** Cards that a mix can take in and nobody is picked for, and the mixes that don't hold this one, that aren't in it yet. */
export function offered(view: View, mix: Wire["Mix"], parts: readonly Part[]): Ref[] {
  const inside = new Set(parts.map((p) => keyOf(refOf(p))));
  const all: Ref[] = [
    ...view.cards.filter((c) => c.mixable && c.most === 0).map((c): Ref => ({ kind: "card", id: c.card })),
    ...view.mixes.filter((m) => m.retired === null && !holds(view.mixes, m.mix, mix.mix)).map((m): Ref => ({ kind: "mix", id: m.mix })),
  ];
  return all.filter((r) => !inside.has(keyOf(r)));
}

export function partsShown(view: View, mix: Wire["Mix"], parts: readonly Part[], showing: Showing): Ref[] {
  switch (showing.kind) {
    case "mix": return parts.map(refOf);
    case "add": return offered(view, mix, parts);
    case "store": return (view.stores.find((s) => s.store === showing.store)?.made_by ?? []).filter((id) => view.cards.find((c) => c.card === id)?.mixable !== false).map((id): Ref => ({ kind: "card", id }));
  }
}
