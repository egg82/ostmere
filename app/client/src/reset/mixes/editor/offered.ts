// What could be added to the mix.
import type { Wire } from "../../../api/reset";
import type { View } from "../../shell/screen";
import { holds, keyOf, mayRun, refOf, type Part, type Ref } from "../shares";

type Day = View["days"][number];

/** A crew's row takes the jobs that it names, anybody else's those too and every job that is nobody else's. A crew of one named person is
 * that person's day. */
export const mayTake = (day: Day, c: Wire["Card"]): boolean => day.may_add.includes(c.card) || (!day.is_crew || day.person !== null) && !c.crews_job && !c.theirs;

/** Cards that a mix can take in on this row and nobody is picked for, and the mixes that don't hold this one, that aren't in it yet.
 * A mix with nothing in it is no choice. */
export function offered(view: View, mix: Wire["Mix"], parts: readonly Part[], day: Day): Ref[] {
  const inside = new Set(parts.map((p) => keyOf(refOf(p))));
  const all: Ref[] = [
    ...view.cards.filter((c) => c.mixable && c.most === 0 && mayTake(day, c)).map((c): Ref => ({ kind: "card", id: c.card })),
    ...view.mixes.filter((m) => m.retired === null && m.parts.some((p) => p.share > 0) && !holds(view.mixes, m.mix, mix.mix) && mayRun(view, day, m.mix)).map((m): Ref => ({ kind: "mix", id: m.mix })),
  ];
  return all.filter((r) => !inside.has(keyOf(r)));
}

/** The cards that make a store and that a mix can take in, those in it too (SC40). */
export const makersOf = (view: View, store: string, day: Day): Ref[] =>
  (view.stores.find((s) => s.store === store)?.made_by ?? [])
    .filter((id) => view.cards.some((c) => c.card === id && c.mixable && mayTake(day, c))).map((id) => ({ kind: "card", id }));
